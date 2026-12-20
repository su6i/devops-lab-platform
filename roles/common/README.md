# Role: common

Applies baseline Debian hardening to all `devops.lab` hosts:

- Installs baseline administrative packages (`curl`, `git`, `jq`, `sudo`, `ufw`, `vim`, `acl`, `dnsutils`).
- Creates generic operator accounts (`ops-admin`, `deploy-bot`) with locked passwords.
- Deploys a hardened OpenSSH `sshd_config` enforcing FIDO2 hardware-backed authentication (`sk-ecdsa-sha2-nistp256@openssh.com`), disabling password authentication and root login.
- Configures UFW with default-deny incoming and default-allow outgoing policies.

## Key Variables

- `common_operator_accounts`: List of operator accounts and optional `sk-ecdsa-sha2-nistp256@openssh.com` public keys.
- `common_ssh_pubkey_accepted_algorithms`: Defaults to `["sk-ecdsa-sha2-nistp256@openssh.com"]`.
- `common_ufw_allowed_tcp_ports`: TCP ports allowed through UFW (default `[22]`).
- `common_ufw_allowed_udp_ports`: UDP ports allowed through UFW (default `[]`).
