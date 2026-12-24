# Runbook: Troubleshooting

## DNS Resolution Failures

Verify queries directly against `infra` (`10.2.1.20`):

```bash
dig @10.2.1.20 harbor.devops.lab
dig @10.2.1.20 grafana.devops.lab
```

Check BIND9 status on `infra`:

```bash
systemctl status named
named-checkconf
```

If testing from an external workstation over an SSH SOCKS5 tunnel (for example `127.0.0.1:1080`), route DNS resolution through the tunnel with `--socks5-hostname`:

```bash
curl -i --socks5-hostname 127.0.0.1:1080 https://cv-dev.devops.lab/health
```

## TLS / Certificate Trust Errors

Confirm the root CA is installed in the host trust store and verify the remote chain:

```bash
openssl s_client -connect gitlab.devops.lab:443 -servername gitlab.devops.lab </dev/null
```

If verification fails, re-run `roles/trust_ca` or follow [cert-rotation.md](cert-rotation.md).

## Docker Swarm Services Not Converging

On `swarm-manager01`:

```bash
docker node ls
docker stack services traefik
docker stack services monitoring
docker service ps --no-trunc monitoring_prometheus
```

Verify encrypted overlay networks exist:

```bash
docker network ls --filter driver=overlay
```

## Prometheus Scrape Targets Down

1. Open `https://prometheus.devops.lab/targets` and inspect the failing job error message.
2. Confirm exporters are reachable inside `monitoring_net`:
   - Traefik: `tasks.traefik_traefik:8082`
   - Docker daemon: `<swarm-host>.devops.lab:9323`
   - Harbor: `harbor.devops.lab:8001`
   - GitLab: `gitlab.devops.lab:9090`
   - `cv` (`dev` / `prod`): `cv-dev:8000/metrics`, `cv-prod:8000/metrics`

## Grafana Login or Dashboard Issues

Check Grafana logs and secret mount on Swarm:

```bash
docker service logs --tail 50 monitoring_grafana
docker secret ls
```

Verify `vault_grafana_admin_password` is present in Ansible Vault and matches the `grafana_admin_password` Docker secret.
