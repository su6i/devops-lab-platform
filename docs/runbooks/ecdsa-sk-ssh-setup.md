# Runbook: FIDO2 Hardware-Backed SSH (`ecdsa-sk`) Setup

## Policy

All hosts in `devops.lab` enforce hardware-backed FIDO2 SSH authentication (`ecdsa-sk`):

- Allowed key type: `ecdsa-sk` (OpenSSH FIDO2 NIST P-256 key algorithm; see `roles/common/templates/sshd_config.j2`)
- Password authentication: disabled
- Direct root login: disabled

## Prerequisites

- OpenSSH >= 8.2 on client and target nodes
- A FIDO2 security key (e.g. YubiKey) with PIN configured

## Generate a Hardware-Backed Key

On your workstation:

```bash
ssh-keygen -t ecdsa-sk -C "ops-admin-hardware-key" -f ~/.ssh/id_ecdsa_sk
```

Touch the security key when prompted. Only the key handle is stored locally; the private key never leaves the hardware token.

For resident (discoverable) keys that can move between workstations:

```bash
ssh-keygen -t ecdsa-sk -O resident -O verify-required -C "ops-admin-hardware-key" -f ~/.ssh/id_ecdsa_sk
```

## Register the Public Key in Ansible Vault

1. Copy the contents of `~/.ssh/id_ecdsa_sk.pub`.
2. Edit the encrypted Vault file:

```bash
ansible-vault edit inventories/lab/group_vars/vault.yml
```

3. Add the public key under `vault_ssh_operator_keys`:

```yaml
vault_ssh_operator_keys:
  ops_admin:
    - "<PASTE-CONTENT-OF-id_ecdsa_sk.pub>"
```

4. Apply the baseline role to distribute authorized keys and enforce SSH policy:

```bash
ansible-playbook playbooks/site.yml --tags common
```

## Verify Access

Test SSH login before closing your existing session:

```bash
ssh -i ~/.ssh/id_ecdsa_sk ansible@10.2.1.20
```
