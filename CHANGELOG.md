# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Repository scaffolding with strict English-only, ASCII-only naming, and secret-hygiene rules.
- Canonical bootloader `CLAUDE.md` and extended `.gitignore` covering Vagrant, Ansible Vault, and PKI private material.
- Placeholder `.env.example` for Harbor, GitLab, Grafana, Ansible Vault, and the planned MCP server.
- Ansible configuration (`ansible.cfg`) with SSH pipelining and Vault password file hook.
- Strict `.yamllint.yml` and `.ansible-lint` configurations.
- `lab` and `vagrant` inventories aligned with the `devops.lab` IP plan and `ecdsa-sk` FIDO2 SSH key policy.
- Master orchestration playbook (`playbooks/site.yml`) with tagged phases (`common`, `dns`, `ntp`, `pki`, `harbor`, `gitlab`, `swarm`, `traefik`, `monitoring`).
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `yamllint`, `ansible-lint`, `shellcheck`, `gitleaks`, and `uv`-managed `pytest` + `ruff` checks for `app/` and `mcp/`.
- Project documentation: `README.md` and `docs/ARCHITECTURE.md` (including ADRs, IP/port matrix, TLS/PKI trust chain, `ecdsa-sk` auth, Harbor+Trivy CVE gate, and observability design).
- Demo application (`app/`) with Flask `/`, `/health`, and Prometheus `/metrics` endpoints, `uv` project config (`app/pyproject.toml`, `app/uv.lock`), pytest unit tests (`app/tests/test_app.py`), multi-stage non-root `app/Dockerfile`, GitLab CI/CD pipeline (`app/.gitlab-ci.yml`) with Trivy `CRITICAL,HIGH` gate, and Docker Swarm digest-based deploy playbook (`playbooks/deploy-app.yml`, `playbooks/templates/demo-app-stack.yml.j2`).
- Monitoring stack role (`roles/monitoring/`) with Prometheus, Grafana, Node Exporter, cAdvisor, alert rules, provisioned overview dashboard JSON, and Traefik HTTPS exposure (`grafana.devops.lab`, `prometheus.devops.lab`).
- Monitoring deployment playbook (`playbooks/monitoring.yml`) and backup/restore playbook (`playbooks/backup-restore.yml`) for PKI, Harbor, and GitLab with `backup` and `restore` tags.
- Local Vagrant lab configuration (`vagrant/Vagrantfile`, `vagrant/README.md`) supporting `light` and `full` profiles on `libvirt` and `virtualbox`.
- Operational runbooks (`docs/runbooks/cert-rotation.md`, `docs/runbooks/backup-restore.md`, `docs/runbooks/troubleshooting.md`, `docs/runbooks/ecdsa-sk-ssh-setup.md`).
- Read-safe stdio MCP server (`mcp/server.py`, `mcp/pyproject.toml`, `mcp/tests/test_server.py`, `mcp/README.md`) exposing `list_inventory`, `list_playbooks`, `list_runbooks`, `read_runbook`, `check_service_health`, and `plan_ansible_run` tools.
