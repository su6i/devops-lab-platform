# Role: bind9

Deploys an authoritative Bind9 DNS server for `devops.lab` on the `infra` host.

## Managed Records

- Infrastructure: `infra`, `dns`, `ntp`, `pki`, `root-ca`
- Platform: `harbor`, `gitlab`, `runner01`
- Swarm cluster: `swarm-manager01..03`, `swarm-worker01..03`
- Ingress services (round-robin on Swarm workers): `app-dev`, `grafana`, `prometheus`, `traefik`
