# Role: trust_ca

Installs the public DevOps Lab Root CA certificate into:

- OS trust stores: Debian/Ubuntu, Arch Linux, and Fedora/RHEL.
- Docker daemon registry trust store: `/etc/docker/certs.d/harbor.devops.lab/ca.crt`.
- Optional Linux desktop browsers (gated by `trust_ca_configure_browsers: true`; defaults to `false` for headless servers):
  - Firefox via `/etc/firefox/policies/policies.json` (`ImportEnterpriseRoots: true` + `Certificates.Install`).
  - Chrome, Chromium, Brave, and Edge via `~/.pki/nssdb` using `certutil -A -t "C,,"`.

Optionally copies runtime-supplied `fullchain.pem` and `wildcard.key` into `/opt/docker/certs` with `0600` permissions on the private key. Never commit private keys to Git.

## Key Variables

| Variable | Default | Description |
| --- | --- | --- |
| `trust_ca_cert_src` | `roles/trust_ca/files/root-ca.crt` | Path to the public Root CA certificate on the control node |
| `trust_ca_cert_content` | `""` | Inline Root CA PEM content (alternative to `trust_ca_cert_src`) |
| `trust_ca_configure_browsers` | `false` | Enable Firefox and Chromium-family NSS browser trust configuration |
| `trust_ca_browser_users` | `[]` | Explicit list of Linux users for `~/.pki/nssdb` updates (defaults to `SUDO_USER` or non-root `user_id`) |
| `trust_ca_firefox_policies_dir` | `/etc/firefox/policies` | Target directory for Firefox enterprise policy JSON |
