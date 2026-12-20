# traefik Role

Deploys Traefik v3 as a Docker Swarm stack providing HTTPS ingress (`80`/`443` with permanent HTTP-to-HTTPS redirect), PKI wildcard TLS certificates mounted via Docker Secrets, Prometheus metrics on `:8082`, and dynamic routes for `app-dev.devops.lab` and `traefik.devops.lab`.

## What It Configures

- Docker Secrets: `traefik_tls_cert` (`/etc/ssl/devops-lab/fullchain.pem`) and `traefik_tls_key` (`/etc/ssl/devops-lab/wildcard.key`, created with `no_log: true`)
- Static config: `/opt/traefik/traefik.yml` (Swarm + File providers, HTTP->HTTPS redirect, Prometheus metrics on `:8082`)
- Dynamic config: `/opt/traefik/dynamic/dynamic-tls.yml` (TLS v1.2+, `app-dev.devops.lab` -> `http://demo-dev:8000`, `traefik.devops.lab` -> `api@internal`)
- Swarm stack: `/opt/traefik/traefik-stack.yml` attached to `app-dev_net` and `monitoring_net`

## Key Variables

| Variable | Default | Description |
| --- | --- | --- |
| `traefik_image` | `traefik:v3.3` | Traefik container image |
| `traefik_http_port` | `80` | HTTP ingress port (redirects to HTTPS) |
| `traefik_https_port` | `443` | HTTPS ingress port |
| `traefik_metrics_port` | `8082` | Prometheus metrics endpoint port |
| `traefik_app_dev_host` | `app-dev.devops.lab` | Public hostname for the dev application |
| `traefik_app_dev_backend_url` | `http://demo-dev:8000` | Upstream service URL on `app-dev_net` |
| `traefik_dashboard_host` | `traefik.devops.lab` | Hostname for the Traefik dashboard |
