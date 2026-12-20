# docker_swarm Role

Installs Docker Engine, configures daemon Prometheus metrics and log rotation, initializes a 3-manager / 3-worker Docker Swarm cluster, creates encrypted overlay networks, and optionally authenticates nodes to Harbor with a read-only robot account.

## What It Configures

- Docker Engine (`docker-ce`, `docker-ce-cli`, `containerd.io`, Buildx, Compose plugin)
- `/etc/docker/daemon.json` with Prometheus metrics (`0.0.0.0:9323`) and `json-file` log rotation (`10m`, max `3` files)
- Swarm initialization on `swarm-manager01`
- Manager/worker joins with `no_log: true` protecting all join tokens
- Encrypted attachable overlay networks:
  - `app-dev_net` (`172.30.21.0/24`)
  - `monitoring_net`
- Optional Harbor pull-only `docker login --password-stdin` (protected with `no_log: true`)

## Key Variables

| Variable | Default | Description |
| --- | --- | --- |
| `docker_swarm_init_manager` | `swarm-manager01` | Primary manager that initializes the Swarm |
| `docker_swarm_metrics_addr` | `0.0.0.0:9323` | Docker daemon Prometheus metrics bind address |
| `docker_swarm_log_max_size` | `10m` | Max container log file size |
| `docker_swarm_log_max_file` | `3` | Max rotated container log files |
| `docker_swarm_harbor_login_enabled` | `false` | Enable Harbor pull-only login when robot credentials are in Vault |
