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
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `yamllint`, `ansible-lint`, `shellcheck`, `gitleaks`, and conditional `pytest`.
- Project documentation: `README.md` and `docs/ARCHITECTURE.md` (including ADRs, IP/port matrix, TLS/PKI trust chain, `ecdsa-sk` auth, Harbor+Trivy CVE gate, and observability design).
