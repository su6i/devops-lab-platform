# Runbook: Backup and Restore

## Overview

`playbooks/backup-restore.yml` manages backups and restores for:

- PKI Intermediate CA (`/opt/pki`)
- Harbor registry (`/opt/harbor`, `/data/harbor`)
- GitLab CE (`gitlab-backup create` and `/srv/gitlab/config`)

Backups are stored under `/var/backups/devops-lab/<service>/` on each target host with mode `0700`.

## Backup Procedure

Run a full backup across PKI, Harbor, and GitLab:

```bash
ansible-playbook playbooks/backup-restore.yml --tags backup
```

Back up a single service by limiting the host:

```bash
ansible-playbook playbooks/backup-restore.yml --tags backup --limit harbor
```

## Restore Procedure

1. Identify the archive timestamp on the target host:

```bash
ls -la /var/backups/devops-lab/
```

2. Run the restore tag with the exact timestamp (`restore_archive_timestamp`):

```bash
ansible-playbook playbooks/backup-restore.yml --tags restore -e restore_archive_timestamp=<TIMESTAMP> --limit pki_intermediate
```

3. For GitLab application data backups (stored inside the container volume), additionally restore the tar archive via `gitlab-backup restore` after configuration has been restored.

## Verification

- PKI: verify CA chain with `openssl verify -CAfile /opt/pki/root/certs/ca.cert.pem /opt/pki/intermediate/certs/intermediate.cert.pem`
- Harbor: `curl -sf https://harbor.devops.lab/api/v2.0/health`
- GitLab: `curl -sf https://gitlab.devops.lab/-/readiness`
