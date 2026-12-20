# Role: monitoring

Deploys the observability stack (Prometheus, Grafana, Node Exporter, and cAdvisor) as a Docker Swarm stack attached to the encrypted `monitoring_net` overlay network and exposed over HTTPS via Traefik.

## Services

| Service | Hostname / Port | Mode | Purpose |
| --- | --- | --- | --- |
| Prometheus | `https://prometheus.devops.lab` (`:9090`) | replicated (1) | Scrapes metrics and evaluates alert rules |
| Grafana | `https://grafana.devops.lab` (`:3000`) | replicated (1) | Pre-provisioned dashboards backed by Prometheus |
| Node Exporter | `:9100` (internal) | global | Host CPU, memory, disk, and network metrics |
| cAdvisor | `:8080` (internal) | global | Per-container resource usage metrics |

## Scrape Targets

- Traefik metrics (`:8082`)
- Docker daemon metrics (`:9323`)
- Node Exporter (`:9100`) on Swarm nodes and core lab VMs
- cAdvisor (`:8080`) on Swarm nodes
- Harbor registry (`harbor.devops.lab:8001`)
- GitLab CE (`gitlab.devops.lab:9090`)
- `demo-app` (`demo-dev:8000/metrics`)

## Alert Rules

Defined in `templates/alerts.yml.j2`:

- `HostDown`: target unreachable for 2m
- `HighCpuUsage`: CPU utilization > 85% for 5m
- `HighDiskUsage`: root/data filesystem usage > 85% for 5m
- `TlsCertificateExpiringSoon`: TLS certificate expires in fewer than 15 days
- `ServiceReplicaDown`: Swarm service running fewer replicas than desired

## Required Vault Variables

- `vault_grafana_admin_password`: initial admin password stored as the `grafana_admin_password` Docker secret (`no_log: true`).

## Usage

```bash
ansible-playbook playbooks/monitoring.yml
```
