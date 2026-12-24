# Runbook: TLS Certificate Rotation

## Overview

The `devops.lab` infrastructure uses a two-tier ECDSA P-384 PKI:

- Offline Root CA (`pki-root`, `10.2.1.25`)
- Online Intermediate CA (`pki-intermediate`, `10.2.1.21`)

All HTTPS services (`harbor.devops.lab`, `gitlab.devops.lab`, `cv-dev.devops.lab`, `cv.devops.lab`, `grafana.devops.lab`, `prometheus.devops.lab`, `traefik.devops.lab`) share the wildcard certificate (`*.devops.lab` + `devops.lab`) distributed to `/etc/ssl/devops-lab/`.

## Triggers

- Prometheus alert `TlsCertificateExpiringSoon` (< 15 days remaining)
- Suspected private key compromise
- Planned annual certificate rotation

## Procedure

1. Verify current certificate expiration on any HTTPS endpoint:

```bash
openssl s_client -connect grafana.devops.lab:443 -servername grafana.devops.lab </dev/null 2>/dev/null | openssl x509 -noout -dates
```

2. Regenerate the wildcard certificate on `pki-intermediate` by running the PKI playbook:

```bash
ansible-playbook playbooks/pki.yml --tags server_cert
```

3. Redistribute the updated `fullchain.pem`, `wildcard.key`, and `root-ca.crt` to all target hosts:

```bash
ansible-playbook playbooks/pki.yml --tags distribute_certs
```

4. Rotate the Docker Swarm secrets used by Traefik (`traefik_tls_cert`, `traefik_tls_key`) and redeploy the Traefik stack so the new certificate is loaded:

```bash
ansible-playbook playbooks/swarm.yml --tags traefik
```

5. Reload Harbor and GitLab TLS listeners if running outside Swarm:

```bash
ansible-playbook playbooks/harbor.yml
ansible-playbook playbooks/gitlab.yml
```

## Verification

Confirm every endpoint serves the new certificate expiry date and passes trust verification against `root-ca.crt`:

```bash
openssl s_client -connect harbor.devops.lab:443 -CAfile /etc/ssl/devops-lab/root-ca.crt </dev/null 2>/dev/null | openssl x509 -noout -subject -dates
```
