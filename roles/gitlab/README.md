# Role: gitlab

Deploys GitLab CE via Docker Compose on `gitlab.devops.lab` with:

- Native HTTPS using the internal PKI wildcard certificate chain from `/etc/ssl/devops-lab/` (`fullchain.pem` and `wildcard.key`).
- Internal Root CA copied into `/srv/gitlab/config/trusted-certs/` so GitLab trusts internal TLS services (such as Harbor).
- SSH Git access exposed on port `2222` (configurable via `gitlab_ssh_port`).
- Prometheus metrics, `gitlab_exporter`, and `node_exporter` enabled for observability scraping.
- Initial root password loaded from Ansible Vault (`vault_gitlab_root_password`) with `no_log: true`.

## Requirements

- Docker Engine and Docker Compose plugin installed on the target host.
- TLS bundle deployed to `/etc/ssl/devops-lab/` via the `distribute_certs` role.
- Root CA trusted on the host via `trust_ca`.
- Encrypted Ansible Vault defining `vault_gitlab_root_password`.

## Key Variables

See `defaults/main.yml` for the complete list. Defaults integrate with `inventories/lab/group_vars/all.yml`:

| Variable | Default | Description |
| --- | --- | --- |
| `gitlab_ce_version` | `17.9.2-ce.0` (or `versions.gitlab_ce`) | GitLab CE container tag |
| `gitlab_hostname` | `gitlab.devops.lab` | GitLab FQDN |
| `gitlab_ssh_port` | `2222` | Host port mapped to container SSH (22) |
| `gitlab_registry_enabled` | `false` | Built-in registry toggle (Harbor is used instead) |
| `gitlab_prometheus_enabled` | `true` | Enable Prometheus metrics exposure |
| `gitlab_prometheus_port` | `9090` | Prometheus listen port |
| `gitlab_node_exporter_port` | `9100` | Node exporter listen port |

## Container Registry and Protected Branches

- **Container Registry:** GitLab's built-in container registry is disabled by default because the lab uses **Harbor** (`harbor.devops.lab/dev/demo-app`, `harbor.devops.lab/prod/demo-app`). Store Harbor robot credentials as protected, masked CI/CD variables in GitLab.
- **Protected Branches:** After initial bootstrap, protect the `main` branch on `demo-app` and restrict `deploiement-prod` to maintainers. Runners mounting the Docker socket must only execute jobs on protected branches (see `roles/gitlab_runner/`).

## Usage

```bash
ansible-playbook -i inventories/lab/hosts.ini playbooks/gitlab.yml --ask-vault-pass
```
