# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added a **Live Demo** preview section and badge in `README.md` linking to `https://cv.amirshirali.com` with an optimized full-page deployment screenshot (`assets/live_demo_preview.jpg`).
- Passed `ansible_user=amir` in `deploy_dev` and `promote_prod` jobs of `app/.gitlab-ci.yml`.
- Configured `deploy_dev` and `promote_prod` in `app/.gitlab-ci.yml` to use `SSH_PRIVATE_KEY` with `ANSIBLE_HOST_KEY_CHECKING: "false"`.
- Removed hard-coded `docker`/`lab` runner tags from `app/.gitlab-ci.yml` so jobs run on the shared online GitLab Runner.
- Explicit `workflow: rules:` in `app/.gitlab-ci.yml` enabling push pipelines on default branch and manual web runs.
- Root `.gitlab-ci.yml` entrypoint including `/app/.gitlab-ci.yml` so GitLab auto-detects the pipeline on every push.
- Side-by-side CV showcase page (`app/templates/index.html`) for both contributors with GitHub, LinkedIn, and portfolio links, `app/.dockerignore`, HTML content negotiation in `app/main.py`, and optional `precheck` stage in `app/.gitlab-ci.yml`.
- Project branding assets (`assets/project_logo_horizontal.jpg` and LinkedIn-safe `assets/project_logo_square.jpg`) and clickable contributor GitHub profiles in `README.md`.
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
- Multi-OS, browser, and Docker CA trust automation: extended `roles/trust_ca/` with optional Linux browser trust (`trust_ca_configure_browsers`, Firefox `policies.json`, Chrome/Chromium/Brave/Edge `~/.pki/nssdb` via `certutil`), added `roles/trust_ca_desktop/` for macOS and Windows workstations (including Firefox policies and Docker Desktop inheritance), added `playbooks/trust-ca-desktop.yml`, and documented all platforms in `docs/runbooks/client-ca-trust.md`.

### Changed

- Widened the CV showcase layout (`1420px`) with single-line role/availability headers, balanced hero headline gradient accent, passing-stage pipeline pills, availability badges, subtle dot-grid backdrop, and hover micro-interactions in `app/templates/index.html`.
- Updated Lakhdar's CV studio portrait (`app/static/avatars/lakhdar.jpg`) to the smiling executive edition with matched framing, and synchronized `docs/ARCHITECTURE.md`, `docs/runbooks/cert-rotation.md`, and `docs/runbooks/troubleshooting.md` with the dual-environment `cv` (`cv-dev.devops.lab` / `cv.devops.lab`) deployment and Traefik Swarm routing.
- Redesigned the CV showcase page (`app/templates/index.html`) with modern layered CSS, studio portrait avatars (`app/static/avatars/`), updated `app/Dockerfile` static packaging, accessible landmarks and focus states, KPI stat cards, vertical experience timelines, CI/CD provenance strip, print styles, and a dark/light theme toggle.
- Configured dual-environment CV deployment (`cv-dev.devops.lab` auto-deploy on `dev`, manual `cv.devops.lab` promotion on `prod`), declarative Traefik v3 Swarm labels in `playbooks/templates/demo-app-stack.yml.j2` on `traefik-public`, and `cv` Harbor image naming in `app/.gitlab-ci.yml`, `playbooks/deploy-app.yml`, and `inventories/lab/group_vars/all.yml`.
- Renamed project references from `devops-lab-pki` to `devops-lab-platform` across documentation.
- Migrated all GitHub Actions Python lint jobs (`yamllint`, `ansible-lint`) to `astral-sh/setup-uv@v5` and `uvx`.
- Rewrote `README.md` to be concise, visual, and accessible to recruiters and non-technical readers; moved deep technical Quickstart, repo tree, `uv` prerequisites, CI details, and multi-OS CA trust matrix into `docs/ARCHITECTURE.md`.
