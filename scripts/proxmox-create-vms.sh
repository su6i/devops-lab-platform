#!/usr/bin/env bash
set -euo pipefail

# ---------------------------------------------------------------------------
# Proxmox Cloud-Init VM Provisioning Script — devops-lab-pki
# Run directly on the Proxmox VE host as root (or a user with qm privileges).
#
# Required environment variable:
#   SSH_PUBKEY - FIDO2 hardware-backed SSH public key
#                (sk-ecdsa-sha2-nistp256@openssh.com ...)
# Optional environment variables:
#   STORAGE, BRIDGE, CIDR_PREFIX, GATEWAY, DNS_SERVER, CI_USER, TEMPLATE_ID
# ---------------------------------------------------------------------------

STORAGE="${STORAGE:-localdir}"
BRIDGE="${BRIDGE:-vmbr0}"
CIDR_PREFIX="${CIDR_PREFIX:-24}"
GATEWAY="${GATEWAY:-10.2.1.254}"
DNS_SERVER="${DNS_SERVER:-1.1.1.1}"
CI_USER="${CI_USER:-ops-admin}"
SSH_PUBKEY="${SSH_PUBKEY:-}"

TEMPLATE_ID="${TEMPLATE_ID:-9000}"
IMAGE_URL="https://cloud.debian.org/images/cloud/bookworm/latest/debian-12-genericcloud-amd64.qcow2"
IMAGE_PATH="/tmp/debian-12-genericcloud-amd64.qcow2"

SSH_KEY_FILE=""

cleanup() {
    if [[ -n "${SSH_KEY_FILE}" && -f "${SSH_KEY_FILE}" ]]; then
        rm -f "${SSH_KEY_FILE}"
    fi
}
trap cleanup EXIT

ensure_template() {
    if qm status "${TEMPLATE_ID}" >/dev/null 2>&1; then
        echo "[INFO] Template VM ${TEMPLATE_ID} already exists; skipping creation."
        return 0
    fi

    if [[ ! -f "${IMAGE_PATH}" ]]; then
        echo "[INFO] Downloading Debian 12 cloud image to ${IMAGE_PATH}..."
        curl -fL "${IMAGE_URL}" -o "${IMAGE_PATH}"
    else
        echo "[INFO] Using cached cloud image at ${IMAGE_PATH}."
    fi

    echo "[INFO] Creating Cloud-Init base template VM ${TEMPLATE_ID}..."
    qm create "${TEMPLATE_ID}" \
        --name debian12-cloudinit \
        --memory 1024 \
        --cores 1 \
        --cpu host \
        --net0 "virtio,bridge=${BRIDGE}"

    qm set "${TEMPLATE_ID}" \
        --scsihw virtio-scsi-single \
        --scsi0 "${STORAGE}:0,import-from=${IMAGE_PATH}"

    qm set "${TEMPLATE_ID}" \
        --ide2 "${STORAGE}:cloudinit" \
        --boot order=scsi0 \
        --serial0 socket \
        --vga serial0 \
        --agent enabled=1

    qm template "${TEMPLATE_ID}"
    echo "[INFO] Template VM ${TEMPLATE_ID} ready."
}

create_vm() {
    local vmid="$1"
    local name="$2"
    local cores="$3"
    local memory="$4"
    local disk_size="$5"
    local ip="$6"
    local onboot="$7"

    if qm status "${vmid}" >/dev/null 2>&1; then
        echo "[INFO] VM ${vmid} (${name}) already exists; skipping."
        return 0
    fi

    echo "[INFO] Cloning VM ${vmid} (${name}) from template ${TEMPLATE_ID}..."
    qm clone "${TEMPLATE_ID}" "${vmid}" \
        --name "${name}" \
        --full 1 \
        --storage "${STORAGE}"

    qm set "${vmid}" \
        --cores "${cores}" \
        --memory "${memory}" \
        --ciuser "${CI_USER}" \
        --sshkeys "${SSH_KEY_FILE}" \
        --ipconfig0 "ip=${ip}/${CIDR_PREFIX},gw=${GATEWAY}" \
        --nameserver "${DNS_SERVER}" \
        --onboot "${onboot}"

    qm disk resize "${vmid}" scsi0 "${disk_size}"
    qm start "${vmid}"
    echo "[INFO] VM ${vmid} (${name}) created and started (${ip}/${CIDR_PREFIX}, onboot=${onboot})."
}

main() {
    for cmd in qm curl mktemp; do
        if ! command -v "${cmd}" >/dev/null 2>&1; then
            echo "[ERROR] Required command not found: ${cmd}" >&2
            exit 1
        fi
    done

    if [[ -z "${SSH_PUBKEY}" ]]; then
        echo "[ERROR] SSH_PUBKEY environment variable is required." >&2
        echo "[ERROR] Provide a valid sk-ecdsa-sha2-nistp256@openssh.com public key." >&2
        exit 1
    fi

    if [[ "${SSH_PUBKEY}" != sk-ecdsa-sha2-nistp256@openssh.com* ]]; then
        echo "[ERROR] SSH_PUBKEY must be an sk-ecdsa-sha2-nistp256@openssh.com hardware key." >&2
        exit 1
    fi

    SSH_KEY_FILE="$(mktemp)"
    printf '%s\n' "${SSH_PUBKEY}" > "${SSH_KEY_FILE}"

    ensure_template

    # Core infrastructure and PKI VMs
    create_vm 320 "infra"            2 2048 "30G" "10.2.1.20" 1
    create_vm 321 "pki-intermediate" 2 2048 "20G" "10.2.1.21" 1
    create_vm 325 "pki-root"         1 1024 "10G" "10.2.1.25" 0

    echo "[INFO] Infrastructure and PKI VM provisioning complete."
}

main "$@"
