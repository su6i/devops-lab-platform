# Role: gitlab_runner

Deploys a dedicated Docker-executor GitLab Runner on `runner01` configured to trust the internal `devops.lab` Root CA without disabling TLS verification.

## Features

- Mounts `/etc/gitlab-runner/certs/root-ca.crt` read-only into both the runner container and every CI job container.
- Sets `tls-ca-file` and standard CA environment variables (`SSL_CERT_FILE`, `GIT_SSL_CAINFO`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`) so Git clone and API calls validate internal TLS without `GIT_SSL_NO_VERIFY`.
- Copies the Root CA to `/etc/gitlab-runner/certs/<gitlab_hostname>.crt` for runner-to-GitLab HTTPS validation.
- Locks the runner to protected branches (`access_level = "ref_protected"`, `locked = true`, `run_untagged = false`) when the host Docker socket (`/var/run/docker.sock`) is mounted.
- Reads the runner token from Ansible Vault (`vault_gitlab_runner_token`, falling back to `vault_gitlab_runner_registration_token`) with `no_log: true`.

## Requirements

- Docker Engine installed on `runner01`.
- Internal Root CA available at `/etc/ssl/devops-lab/root-ca.crt` (via `distribute_certs` or `trust_ca`).
- Encrypted Ansible Vault defining `vault_gitlab_runner_token` (or `vault_gitlab_runner_registration_token`).

## Key Variables

See `defaults/main.yml` for the complete list. Defaults integrate with `inventories/lab/group_vars/all.yml`:

| Variable | Default | Description |
| --- | --- | --- |
| `gitlab_runner_version` | `alpine-v17.9.1` (or `versions.gitlab_runner`) | GitLab Runner image tag |
| `gitlab_runner_gitlab_url` | `https://gitlab.devops.lab` | GitLab server URL |
| `gitlab_runner_tags` | `['docker', 'lab']` | Runner tags |
| `gitlab_runner_mount_docker_socket` | `true` | Mount `/var/run/docker.sock` for image builds |
| `gitlab_runner_locked` | `true` | Lock runner to assigned project(s) |
| `gitlab_runner_run_untagged` | `false` | Reject untagged jobs |
| `gitlab_runner_access_level` | `ref_protected` | Restrict to protected branches/tags |

## Usage

```bash
ansible-playbook -i inventories/lab/hosts.ini playbooks/gitlab.yml --ask-vault-pass
```
