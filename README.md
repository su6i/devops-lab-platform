# devops-lab-pki

Infrastructure-as-code repository for an internal DevOps platform under the `devops.lab` domain. The platform integrates a two-tier ECDSA PKI, internal DNS/NTP, a Harbor container registry with Trivy vulnerability gating, GitLab CE with CI runners, a Docker Swarm cluster behind Traefik TLS ingress, and Prometheus/Grafana observability.

![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)
![IaC](https://img.shields.io/badge/IaC-Ansible-black)
![Auth](https://img.shields.io/badge/SSH-ecdsa--sk%20(FIDO2)-green)
![Secrets](https://img.shields.io/badge/Secrets-Ansible%20Vault-orange)

## Architecture Overview

```mermaid
flowchart LR
  subgraph Control["Control & Core Services"]
    infra["infra (10.2.1.20)\nDNS / NTP / Ansible"]
    rootca["pki-root (10.2.1.25)\nOffline Root CA"]
    intca["pki-intermediate (10.2.1.21)\nIntermediate CA"]
    harbor["harbor (10.2.1.22)\nHarbor + Trivy Gate"]
    gitlab["gitlab (10.2.1.23)\nGitLab CE"]
    runner["runner01 (10.2.1.24)\nGitLab Runner"]
  end

  subgraph Swarm["Docker Swarm Cluster"]
    mgr["swarm-manager01..03\n(10.2.1.30-32)"]
    wrk["swarm-worker01..03\n(10.2.1.33-35)\nTraefik Ingress"]
    obs["Prometheus + Grafana\nObservability Stack"]
  end

  rootca -. "Signs Intermediate CA" .-> intca
  intca --> harbor
  intca --> gitlab
  intca --> wrk
  gitlab --> runner
  runner --> harbor
  harbor --> wrk
  mgr --> wrk
  wrk --> obs
```

For the full IP/port matrix, TLS trust chain, CVE policy, and Architecture Decision Records, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Key Design Decisions

- **SSH Authentication (`ecdsa-sk`):** FIDO2 hardware-backed SSH keys (`ecdsa-sk`) replace standard software `ed25519` keys across all managed hosts. Password authentication and direct root login are disabled.
- **Secrets Management:** Runtime credentials and tokens are excluded from Git and managed with Ansible Vault (`ansible-vault`). Local defaults are documented in [.env.example](.env.example).
- **Container Security Gate:** Harbor runs Trivy scanning on push and enforces a configurable severity gate (`HIGH,CRITICAL`) before images are pulled into Docker Swarm.
- **Observability:** Prometheus scrapes node, Docker, Traefik, and application metrics; Grafana provides dashboards and alerting backed by internal TLS certificates.
- **MCP Server:** A read-safe stdio Model Context Protocol (MCP) server under [mcp/](mcp/README.md) exposes inventory, playbook, runbook, TCP health probe, and dry-run Ansible command planning tools to AI assistants.

## Repository Layout

```text
.
├── .github/workflows/ci.yml   # GitHub Actions: yamllint, ansible-lint, shellcheck, gitleaks, pytest
├── docs/ARCHITECTURE.md       # Single source of truth architecture and ADRs
├── mcp/                       # Stdio MCP server for safe AI-assisted lab operations
├── inventories/
│   ├── lab/                   # Proxmox / physical lab inventory (10.2.1.20-40)
│   └── vagrant/               # Local Vagrant test inventory (192.168.56.20-40)
├── playbooks/site.yml         # Tagged master orchestration playbook
├── ansible.cfg                # Ansible defaults and SSH pipelining config
├── .ansible-lint              # Production profile Ansible lint config
├── .yamllint.yml              # Strict YAML lint config
├── .env.example               # Placeholder environment variables (no secrets)
├── CHANGELOG.md               # Release and change history
└── CLAUDE.md                  # Generic agent bootloader (no project data)
```

## Two-Person Collaboration Split

| Track | Primary Scope | Owned Components |
| --- | --- | --- |
| Track A -- Core & Security | Network foundation, identity, trust chain | `infra` (DNS/NTP), `pki-root`, `pki-intermediate`, `ecdsa-sk` SSH hardening, Ansible Vault policies, `harbor` + Trivy gate |
| Track B -- Platform & Delivery | CI/CD, runtime orchestration, observability | `gitlab`, `runner01`, `swarm` cluster, `traefik` ingress, Prometheus/Grafana stack, demo app, `mcp/` server |

Both tracks share pull-request review duties on `playbooks/site.yml`, inventory contracts, and `docs/ARCHITECTURE.md`.

## Quickstart

### Prerequisites

- `ansible-core` and `ansible-lint`
- `yamllint`
- FIDO2 hardware security key with an `ecdsa-sk` SSH key pair (`ssh-keygen -t ecdsa-sk`)
- Local `.env` copied from `.env.example` (do not commit `.env`)

### 1. Local Validation (Vagrant Inventory)

```bash
cp .env.example .env
ansible-inventory -i inventories/vagrant/hosts.ini --list
ansible-playbook -i inventories/vagrant/hosts.ini playbooks/site.yml --syntax-check
ansible-playbook -i inventories/vagrant/hosts.ini playbooks/site.yml --check --tags common,dns,ntp
```

### 2. Lab Deployment (Proxmox / `devops.lab`)

Ensure your hardware security key is connected and your SSH agent has the `ecdsa-sk` key loaded before running playbooks against `inventories/lab/hosts.ini`:

```bash
ssh-add ~/.ssh/id_ecdsa_sk
ansible-playbook -i inventories/lab/hosts.ini playbooks/site.yml --tags common,dns,ntp,pki
ansible-playbook -i inventories/lab/hosts.ini playbooks/site.yml --tags harbor,gitlab,swarm,traefik,monitoring
```

When Ansible Vault encrypted variable files are present, pass `--ask-vault-pass` or configure `vault_password_file` in `ansible.cfg` pointing to an untracked `.vault_pass` file.

## CI Checks

GitHub Actions (`.github/workflows/ci.yml`) runs on pushes and pull requests to `main`:

- `yamllint -c .yamllint.yml .`
- `ansible-lint -c .ansible-lint playbooks/`
- `shellcheck` on any `.sh` files
- `gitleaks` full-history secret scan
- `pytest` when `app/tests` or `mcp/tests` exist

## License

To be defined by repository maintainers.
