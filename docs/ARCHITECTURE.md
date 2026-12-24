# Architecture Documentation

This document is the single source of truth for the technical architecture, network plan, security controls, observability stack, developer quickstart, CI gates, and Architecture Decision Records (ADRs) for `devops-lab-platform`.

## 1. System Topology

```mermaid
flowchart TB
  client["Operator Workstation\n(FIDO2 ecdsa-sk key)"]
  dns["infra (10.2.1.20)\nDNS / NTP / Ansible Control"]
  root["pki-root (10.2.1.25)\nOffline Root CA"]
  inter["pki-intermediate (10.2.1.21)\nIntermediate CA"]
  harbor["harbor (10.2.1.22)\nHarbor Registry + Trivy"]
  gitlab["gitlab (10.2.1.23)\nGitLab CE"]
  runner["runner01 (10.2.1.24)\nGitLab Runner"]

  subgraph swarm["Docker Swarm Cluster"]
    m1["swarm-manager01 (10.2.1.30)"]
    m2["swarm-manager02 (10.2.1.31)"]
    m3["swarm-manager03 (10.2.1.32)"]
    w1["swarm-worker01 (10.2.1.33)"]
    w2["swarm-worker02 (10.2.1.34)"]
    w3["swarm-worker03 (10.2.1.35)"]
  end

  client -- "SSH (ecdsa-sk)" --> dns
  dns -- "Ansible over SSH (ecdsa-sk)" --> inter
  dns -- "Ansible over SSH (ecdsa-sk)" --> harbor
  dns -- "Ansible over SSH (ecdsa-sk)" --> gitlab
  dns -- "Ansible over SSH (ecdsa-sk)" --> runner
  dns -- "Ansible over SSH (ecdsa-sk)" --> m1
  root -. "Cross-signed cert (offline)" .-> inter
  gitlab --> runner
  runner -- "Push & Scan" --> harbor
  harbor -- "Pull (CVE-gated)" --> w1
  m1 --- m2 --- m3
  m1 --> w1
  m1 --> w2
  m1 --> w3
```

## 2. IP and Port Matrix

Domain: `devops.lab` (lab pool: `10.2.1.20` - `10.2.1.40`).

| Hostname | DNS Label / Alias | IP Address | Primary Role | Key Exposed Ports |
| --- | --- | --- | --- | --- |
| `infra` | `dns`, `ntp` | `10.2.1.20` | DNS, NTP, Ansible control node | `22/tcp`, `53/udp,tcp`, `123/udp` |
| `pki-intermediate` | `pki` | `10.2.1.21` | Online Intermediate CA | `22/tcp`, `443/tcp` |
| `harbor` | `harbor` | `10.2.1.22` | Harbor registry and Trivy scanner | `22/tcp`, `80/tcp`, `443/tcp` |
| `gitlab` | `gitlab` | `10.2.1.23` | GitLab CE source and CI server | `22/tcp`, `80/tcp`, `443/tcp` |
| `runner01` | `runner01` | `10.2.1.24` | GitLab Runner (Docker executor) | `22/tcp` |
| `pki-root` | `root-ca` | `10.2.1.25` | Offline Root CA (bootstrap only) | `22/tcp` (bootstrap window only) |
| `swarm-manager01` | `swarm-manager01` | `10.2.1.30` | Swarm Raft manager | `22/tcp`, `2377/tcp`, `7946/tcp,udp`, `4789/udp` |
| `swarm-manager02` | `swarm-manager02` | `10.2.1.31` | Swarm Raft manager | `22/tcp`, `2377/tcp`, `7946/tcp,udp`, `4789/udp` |
| `swarm-manager03` | `swarm-manager03` | `10.2.1.32` | Swarm Raft manager | `22/tcp`, `2377/tcp`, `7946/tcp,udp`, `4789/udp` |
| `swarm-worker01` | `swarm-worker01` | `10.2.1.33` | Swarm worker and Traefik ingress | `22/tcp`, `80/tcp`, `443/tcp`, `7946/tcp,udp`, `4789/udp` |
| `swarm-worker02` | `swarm-worker02` | `10.2.1.34` | Swarm worker and Traefik ingress | `22/tcp`, `80/tcp`, `443/tcp`, `7946/tcp,udp`, `4789/udp` |
| `swarm-worker03` | `swarm-worker03` | `10.2.1.35` | Swarm worker and Traefik ingress | `22/tcp`, `80/tcp`, `443/tcp`, `7946/tcp,udp`, `4789/udp` |

Upstream NTP target: `10.99.99.254`. Local Vagrant testing mirrors the same logical groups inside `192.168.56.20` - `192.168.56.40` under `vagrant.devops.lab` with a reduced topology (1 manager, 1 worker).

## 3. TLS and PKI Trust Chain

The lab uses a two-tier ECDSA PKI to keep the root private key offline while allowing routine leaf certificate issuance from the intermediate CA.

```mermaid
flowchart LR
  root["Root CA\npki-root (10.2.1.25)\nECDSA secp384r1 / SHA-384\nOffline after bootstrap"]
  inter["Intermediate CA\npki-intermediate (10.2.1.21)\nECDSA secp384r1 / SHA-384\nOnline signer"]
  leaf["Wildcard / Service Certs\nDNS: devops.lab\nDNS: *.devops.lab"]

  root --> inter --> leaf
```

- **Key Parameters:** `secp384r1` curve, `sha384` signature digest.
- **Subject Alternative Names (SANs):** `DNS:devops.lab`, `DNS:*.devops.lab` (plus service-specific SANs when issued individually).
- **Private Key Handling:** Private keys never enter Git. Ignored paths include `*.key`, `*.pem`, `*.p12`, `secrets/`, and `pki/private/`.
- **Trust Distribution:** The root CA public certificate is installed in the OS trust store of all lab hosts, Docker daemon trust directories (for Harbor), and operator browsers/workstations. See [Section 12: Multi-OS, Browser & Docker CA Trust Matrix](#12-multi-os-browser-and-docker-ca-trust-matrix) and [docs/runbooks/client-ca-trust.md](runbooks/client-ca-trust.md).

## 4. SSH Authentication (`ecdsa-sk` FIDO2 Hardware Keys)

All managed hosts enforce FIDO2 security-key-backed SSH authentication (`ecdsa-sk`), replacing software-only `ed25519` keys.

- **Allowed key type:** `ecdsa-sk` (resident or non-resident OpenSSH security key).
- **Disabled mechanisms:** `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`.
- **Rationale:** Software keys on disk can be exfiltrated if a workstation is compromised. Requiring a physical FIDO2 touch (`ecdsa-sk`) binds authentication to hardware possession.
- **Provisioning:** Managed via the `common` Ansible phase using `ssh_key_type: ecdsa-sk` declared in `inventories/lab/group_vars/all.yml`.

## 5. Secrets Management (Ansible Vault)

- Sensitive variables (Harbor admin/robot tokens, GitLab root/runner tokens, Grafana admin password, MCP API token) are stored in Ansible Vault encrypted files rather than plain YAML.
- The vault password file (`.vault_pass`) is excluded in `.gitignore` and must never be committed.
- `.env.example` documents expected variable names with non-secret placeholders only.
- CI runs `gitleaks` on full Git history (`fetch-depth: 0`) to detect accidental credential commits.

## 6. Harbor Container Registry and Trivy CVE Gate

Harbor (`harbor.devops.lab`) acts as the internal container registry with integrated Trivy vulnerability scanning:

1. GitLab Runner (`runner01`) builds container images and pushes them to `harbor.devops.lab/devops-lab`.
2. Harbor triggers an automatic Trivy scan on image push.
3. Images containing vulnerabilities matching `HIGH` or `CRITICAL` (`trivy_severity_gate: "HIGH,CRITICAL"`) are blocked from being pulled by Swarm nodes (`prevent_vulnerable_pull: true`).
4. Exceptions require an explicit, time-bounded CVE allowlist entry reviewed in a pull request.

## 7. Docker Swarm and Traefik Ingress

- **Cluster:** 3 managers (`swarm-manager01..03`) maintain Raft quorum; 3 workers (`swarm-worker01..03`) run application workloads and ingress routers.
- **Ingress:** Traefik v3 runs on Swarm with `--providers.swarm=true`, `--providers.swarm.exposedbydefault=false`, and `--providers.swarm.network=traefik-public`, listening on ports `80/tcp` (HTTP -> HTTPS redirect) and `443/tcp` (wildcard `*.devops.lab` TLS termination).
- **Dual-Environment CV Delivery (`cv`):** GitLab CI builds and scans a single immutable image (`harbor.devops.lab/dev/cv@sha256:...`), then deploys via `playbooks/deploy-app.yml` with declarative Traefik Swarm labels on `traefik-public`:
  - **`dev` (automatic on push to `main`):** stack `cv-dev`, 1 replica, routed to `https://cv-dev.devops.lab` with automated `/health` verification.
  - **`prod` (manual promotion gate via `when: manual` + `allow_failure: true`):** stack `cv-prod`, 2 replicas with `start-first` zero-downtime rolling updates and automatic rollback, routed to `https://cv.devops.lab`.

## 8. Observability (Prometheus and Grafana)

- **Metrics Collection:** Prometheus (`prometheus.devops.lab`, `15s` scrape interval, `15d` retention) collects metrics from:
  - `node_exporter` on all lab hosts (CPU, memory, disk, network)
  - `cAdvisor` / Docker Engine metrics on Swarm nodes
  - Traefik internal metrics endpoint (request rate, latency, status codes)
  - Harbor and GitLab exporter endpoints where enabled
- **Visualization and Alerting:** Grafana (`grafana.devops.lab`) presents dashboards for host health, Swarm service availability, Traefik ingress traffic, and certificate expiration windows. Alerts target expiring TLS certificates, failing Swarm replicas, high disk usage, and Harbor scan failures.

## 9. MCP Server (`mcp/`)

A lightweight Python stdio JSON-RPC 2.0 Model Context Protocol (MCP) server under `mcp/` supports safe, auditable AI-assisted operations tooling:

- **Scope:** Read-only tools for inventory inspection (`list_inventory`), playbook discovery (`list_playbooks`), runbook browsing and retrieval (`list_runbooks`, `read_runbook`), TCP service reachability probes (`check_service_health`), and dry-run Ansible command planning (`plan_ansible_run`).
- **Security:** Runs over stdio with strict allowlists (`env` in `lab`/`vagrant`, allowlisted probe targets, strict filename and tag validation), rejects path traversal and shell metacharacters, never executes destructive commands, and is tested with `pytest` under `mcp/tests` and linted with `ruff`.

## 10. Two-Person Collaboration Model

Work is divided into two parallel tracks to minimize merge conflicts and enforce peer review:

- **Track A (Core & Security):** `infra` (DNS, NTP, Ansible control), `pki-root`, `pki-intermediate`, `ecdsa-sk` SSH hardening, Ansible Vault policies, `harbor` + Trivy CVE gate.
- **Track B (Platform & Delivery):** `gitlab`, `runner01`, `swarm` cluster, `traefik` ingress, Prometheus/Grafana observability stack, `cv` showcase app (`app/`), `mcp/` server.

Ansible control paths on `infra` mirror team separation (`/srv/ansible/teams/` with groups `team-pki`, `team-harbor`, `team-swarm`, `team-gitlab`, and production deployments under `/srv/ansible/deploiement/prod`).

## 11. Architecture Decision Records (ADRs)

### ADR-001: Two-Tier ECDSA PKI with Offline Root CA

- **Status:** Accepted
- **Context:** Lab services require valid HTTPS without exposing the root signing key on an always-on host.
- **Decision:** Deploy `pki-root` (`10.2.1.25`) as an offline bootstrap-only Root CA and `pki-intermediate` (`10.2.1.21`) as the online signer using `secp384r1` and `sha384`.
- **Consequences:** Compromising the intermediate host allows revocation and re-issuance without replacing the root trust anchor across clients.

### ADR-002: Replace Software `ed25519` SSH Keys with FIDO2 `ecdsa-sk`

- **Status:** Accepted
- **Context:** Static private keys on operator laptops present an elevated credential-theft risk for infrastructure automation.
- **Decision:** Standardize on FIDO2 hardware-backed `ecdsa-sk` keys and disable password authentication and direct root login.
- **Consequences:** Requires physical security keys for interactive and agent-forwarded SSH access; Vagrant and lab inventories both enforce the same `ssh_key_type: ecdsa-sk` policy.

### ADR-003: Harbor with Trivy Severity Gating

- **Status:** Accepted
- **Context:** CI builds must not promote container images with known severe vulnerabilities to Docker Swarm.
- **Decision:** Run Harbor with embedded Trivy scanning configured to block pulls on `HIGH` and `CRITICAL` findings.
- **Consequences:** Introduces a brief scan delay after push and requires periodic base image updates to keep pipelines green.

### ADR-004: Docker Swarm with Traefik over Kubernetes

- **Status:** Accepted
- **Context:** A 6-node lab (3 managers, 3 workers) benefits from high availability without the memory and operational overhead of a full Kubernetes control plane.
- **Decision:** Use Docker Swarm with Traefik for TLS termination and routing.
- **Consequences:** Lower resource footprint and faster onboarding while keeping declarative stacks, Raft quorum, overlay networks, and rolling updates.

### ADR-005: Single Monorepo with Strict Hygiene and CI Gates

- **Status:** Accepted
- **Context:** Earlier multi-repo layouts drifted in parameter definitions and lacked automated linting or secret detection.
- **Decision:** Consolidate inventories, playbooks, docs, and CI into `devops-lab-platform` with strict English-only content, ASCII filenames, Ansible Vault, `uv`-only Python tooling, and GitHub Actions (`yamllint`, `ansible-lint`, `shellcheck`, `gitleaks`, `pytest`, `ruff`).
- **Consequences:** Single source of truth for network parameters and automated blocking of lint errors and secret leaks before merge.

## 12. Multi-OS, Browser, and Docker CA Trust Matrix

| Platform | System Store | Browsers | Docker | Ansible Role |
| --- | --- | --- | --- | --- |
| macOS (`Darwin`) | `/Library/Keychains/System.keychain` | Safari, Chrome, Brave, Edge (inherit System keychain); Firefox (`/Applications/Firefox.app/Contents/Resources/distribution/policies.json`) | Docker Desktop inherits System keychain | `roles/trust_ca_desktop` |
| Windows | `LocalMachine\Root` | Chrome, Edge, Brave (inherit OS store); Firefox (`C:\Program Files\Mozilla Firefox\distribution\policies.json`) | Docker Desktop inherits Windows Root store | `roles/trust_ca_desktop` |
| Debian / Ubuntu | `/usr/local/share/ca-certificates/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |
| Fedora / RHEL | `/etc/pki/ca-trust/source/anchors/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |
| Arch Linux | `/etc/ca-certificates/trust-source/anchors/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |

Headless Linux servers keep `trust_ca_configure_browsers: false` (default) so browser packages and NSS tooling are never installed unnecessarily.

## 13. Repository Layout

```text
.
├── .github/workflows/ci.yml   # GitHub Actions (uv/uvx only): yamllint, ansible-lint, shellcheck, gitleaks, pytest, ruff
├── app/                       # CV showcase Flask app, studio avatars, Dockerfile, GitLab CI, and pytest suite
├── docs/
│   ├── ARCHITECTURE.md        # Single source of truth architecture and ADRs
│   └── runbooks/              # Operational runbooks (PKI rotation, client CA trust, SSH, backup/restore, troubleshooting)
├── inventories/
│   ├── lab/                   # Proxmox / physical lab inventory (10.2.1.20-40)
│   └── vagrant/               # Local Vagrant test inventory (192.168.56.20-40)
├── mcp/                       # Stdio MCP server for safe AI-assisted lab operations
├── playbooks/                 # Master site.yml and focused operational playbooks
├── roles/                     # Ansible roles including trust_ca, trust_ca_desktop, and monitoring
├── vagrant/                   # Local Vagrantfile and instructions
├── ansible.cfg                # Ansible defaults and SSH pipelining config
├── .ansible-lint              # Production profile Ansible lint config
├── .yamllint.yml              # Strict YAML lint config
├── .env.example               # Placeholder environment variables (no secrets)
├── CHANGELOG.md               # Release and change history
└── CLAUDE.md                  # Generic agent bootloader (no project data)
```

## 14. Developer Quickstart & Prerequisites

All Python tooling and CI checks use `uv` and `uvx` exclusively.

### Prerequisites

- `uv` (installs Python, `pytest`, `ruff`, and runs `yamllint` / `ansible-lint` via `uvx`)
- FIDO2 hardware security key with an `ecdsa-sk` SSH key pair (`ssh-keygen -t ecdsa-sk`)
- Local `.env` copied from `.env.example` (never commit `.env`)

### 1. Local Validation (Vagrant Inventory)

```bash
cp .env.example .env
uvx --from ansible-core ansible-inventory -i inventories/vagrant/hosts.ini --list
uvx --from ansible-core ansible-playbook -i inventories/vagrant/hosts.ini playbooks/site.yml --syntax-check
uvx --from ansible-core ansible-playbook -i inventories/vagrant/hosts.ini playbooks/site.yml --check --tags common,dns,ntp
```

### 2. Lab Deployment (Proxmox / `devops.lab`)

Ensure your hardware security key is connected and your SSH agent has the `ecdsa-sk` key loaded before running playbooks against `inventories/lab/hosts.ini`:

```bash
ssh-add ~/.ssh/id_ecdsa_sk
ansible-playbook -i inventories/lab/hosts.ini playbooks/site.yml --tags common,dns,ntp,pki
ansible-playbook -i inventories/lab/hosts.ini playbooks/site.yml --tags harbor,gitlab,swarm,traefik,monitoring
```

When Ansible Vault encrypted variable files are present, pass `--ask-vault-pass` or configure `vault_password_file` in `ansible.cfg` pointing to an untracked `.vault_pass` file.

### 3. Workstation CA Trust

```bash
ansible-playbook -i <INVENTORY> playbooks/trust-ca-desktop.yml
ansible-playbook -i <INVENTORY> playbooks/site.yml --tags pki -e trust_ca_configure_browsers=true
```

## 15. CI Checks

GitHub Actions (`.github/workflows/ci.yml`) runs on pushes and pull requests to `main` using `astral-sh/setup-uv@v5`:

- `uvx yamllint -c .yamllint.yml .`
- `uvx --from ansible-lint --with ansible-core ansible-lint -c .ansible-lint playbooks/ roles/`
- `shellcheck` on any `.sh` files
- `gitleaks` full-history secret scan
- `uv run --directory app pytest -q && uv run --directory app ruff check .`
- `uv run --directory mcp pytest -q && uv run --directory mcp ruff check .`
