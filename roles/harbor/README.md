# Role: harbor

Deploys Harbor container registry on `harbor.devops.lab` with:

- Native HTTPS using the PKI wildcard certificate (`/etc/ssl/devops-lab/fullchain.pem` and `/etc/ssl/devops-lab/wildcard.key`).
- Built-in **Trivy** vulnerability scanner (`--with-trivy`).
- Prometheus metrics endpoint enabled on port `8001` (`/metrics`).
- Automated idempotent REST API provisioning (`tasks/configure-api.yml`):
  - Private projects `dev` and `prod`
  - Scan-on-push (`auto_scan: "true"`)
  - Deployment CVE gate (`prevent_vul: "true"`, `severity: "high"`)
  - Least-privilege system robot accounts:
    - `gitlab-ci-push` (push + pull on `dev` and `prod`)
    - `swarm-pull-only` (pull only on `dev` and `prod`)

## Requirements

- Docker Engine and Docker Compose plugin installed on the target host.
- TLS certificate bundle deployed to `/etc/ssl/devops-lab/` via the `distribute_certs` role.
- Root CA trusted on clients and the Harbor host via `trust_ca`.
- Encrypted Ansible Vault defining:
  - `vault_harbor_admin_password`
  - `vault_harbor_db_password`

## Key Variables

See `defaults/main.yml` for the full list. Key defaults integrate with `inventories/lab/group_vars/all.yml`:

| Variable | Default | Description |
| --- | --- | --- |
| `harbor_version` | `2.12.2` (or `versions.harbor`) | Harbor offline installer version |
| `harbor_hostname` | `harbor.devops.lab` | Registry FQDN |
| `harbor_trivy_enabled` | `true` | Enable built-in Trivy scanner (`--with-trivy`) |
| `harbor_metrics_enabled` | `true` | Enable Prometheus metrics endpoint |
| `harbor_metrics_port` | `8001` | Metrics listen port |
| `harbor_configure_api` | `true` | Provision projects and robot accounts via API |

## Image Naming Convention

```text
harbor.devops.lab/<project>/<application>:<full-git-sha>
```

Example:

```text
harbor.devops.lab/dev/demo-app:a1b2c3d4e5f678901234567890abcdef12345678
harbor.devops.lab/prod/demo-app@sha256:<digest>
```

## Robot Account Secrets

Harbor returns robot account tokens only once at creation time. The role sets `no_log: true` on all API tasks handling credentials or robot responses so secrets never leak into logs. Rotate or distribute newly created robot credentials through Ansible Vault or another encrypted channel.

## Usage

```bash
ansible-playbook -i inventories/lab/hosts.ini playbooks/harbor.yml --ask-vault-pass
```
