# Role: dns_client

Configures Linux hosts to resolve the internal `devops.lab` zone via Bind9 on `infra`.
Supports both `systemd-resolved` drop-in configuration and classic `/etc/resolv.conf` plus `/etc/resolv.conf.head`.
