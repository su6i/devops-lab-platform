<div align="center">

<img src="assets/project_logo_horizontal.jpg" width="600" alt="devops-lab-platform Logo">

<h1>devops-lab-platform</h1>

<p align="center">
  <img src="https://img.shields.io/badge/CI-GitHub%20Actions%20(uv)-blue" alt="CI">
  <img src="https://img.shields.io/badge/IaC-Ansible-black" alt="IaC">
  <img src="https://img.shields.io/badge/SSH-ecdsa--sk%20(FIDO2)-green" alt="SSH">
  <img src="https://img.shields.io/badge/Secrets-Ansible%20Vault-orange" alt="Secrets">
  <img src="https://img.shields.io/badge/Registry%20Gate-Trivy%20CVE-red" alt="Security">
  <a href="https://cv.amirshirali.com"><img src="https://img.shields.io/badge/Live%20Demo-cv.amirshirali.com-0284c7" alt="Live Demo"></a>
</p>

<strong>A self-hosted, zero-trust DevOps platform built completely as code.</strong><br>
<sub>From cryptographic identity and automated vulnerability gating to CI/CD, high-availability container orchestration, monitoring, and AI-assisted operations, every layer is reproducible and audited.</sub>

</div>

---

## How It Works

```mermaid
flowchart LR
  dev["Developer\n(Hardware Key)"] -->|"Git Push"| gl["GitLab CE\n(CI/CD Pipeline)"]
  gl -->|"Build & Scan"| hb["Harbor Registry\n(Trivy CVE Gate)"]
  hb -->|"Verified Image"| sw["Docker Swarm\n(Traefik HTTPS)"]
  sw --> obs["Prometheus & Grafana\n(Live Dashboards & Alerts)"]
  pki["Two-Tier PKI\n(Offline Root CA)"] -.->|"Trusted TLS"| gl
  pki -.->|"Trusted TLS"| hb
  pki -.->|"Trusted TLS"| sw
  pki -.->|"Trusted TLS"| obs
```

## What This Platform Demonstrates

- **Zero-Trust PKI Across Every Device:** An offline Root CA signs an online Intermediate CA, issuing trusted HTTPS certificates automatically to Linux servers, macOS, Windows, major browsers (Safari, Chrome, Chromium, Brave, Edge, Firefox), and Docker.
- **Hardware-Backed SSH (`ecdsa-sk`):** Logins require a physical FIDO2 security key touch. Passwords and direct root access are turned off everywhere.
- **Automated Security Gating (Trivy):** Every container image is scanned for known vulnerabilities on push. Images with `HIGH` or `CRITICAL` issues are blocked before they can reach production.
- **Self-Hosted GitLab CI/CD:** Code changes build, test, scan, and deploy automatically through a private GitLab server and dedicated runner.
- **Resilient Hosting & HTTPS Ingress:** A six-node Docker Swarm cluster runs workloads behind Traefik with automatic TLS termination and rolling updates.
- **Built-In Observability:** Prometheus collects host, container, and traffic metrics while Grafana turns them into live dashboards and proactive expiry/health alerts.
- **AI Operations MCP Server:** A read-safe Model Context Protocol server lets AI assistants inspect inventory, read runbooks, probe service health, and plan dry-run changes without risking destructive commands.

## Explore the Documentation

- **Technical Deep Dive:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — full IP/port matrix, TLS trust chain, Quickstart CLI commands, repository layout, `uv` setup, CI details, multi-OS/browser CA trust matrix, and Architecture Decision Records (ADRs).
- **Client Workstation Trust Guide:** [docs/runbooks/client-ca-trust.md](docs/runbooks/client-ca-trust.md) — setup for macOS, Windows, Linux, Chrome, Brave, Edge, Firefox, and Docker Desktop.
- **Operational Runbooks:** [Certificate Rotation](docs/runbooks/cert-rotation.md) · [Backup & Restore](docs/runbooks/backup-restore.md) · [Hardware SSH Setup](docs/runbooks/ecdsa-sk-ssh-setup.md) · [Troubleshooting](docs/runbooks/troubleshooting.md)
- **MCP Server:** [mcp/README.md](mcp/README.md)

## Live Demo

The containerized showcase application built and deployed by this pipeline runs internally in the lab across dual environments (`https://cv-dev.devops.lab` auto-deployed on push, `https://cv.devops.lab` via manual production promotion) and is publicly accessible at **[cv.amirshirali.com](https://cv.amirshirali.com)** (with live [`/health`](https://cv.amirshirali.com/health) and [`/metrics`](https://cv.amirshirali.com/metrics) endpoints):

<div align="center">
  <a href="https://cv.amirshirali.com">
    <img src="assets/live_demo_preview.jpg" width="880" alt="Live deployment preview of devops-lab-platform CV showcase">
  </a>
</div>

## Team & Contributors

This platform is built as a two-person engineering collaboration across Core Security and Platform Delivery:

- **Amir Shirali Pour** ([@su6i](https://github.com/su6i)) — Core infrastructure, PKI & trust automation, security hardening, and platform architecture
- **Nedder Belbia** ([@Matrix344](https://github.com/Matrix344)) — Platform delivery, CI/CD, orchestration, and observability

## License

To be defined by repository maintainers.
