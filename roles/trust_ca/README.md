# Role: trust_ca

Installs the public DevOps Lab Root CA certificate into:

- OS trust stores: Debian/Ubuntu, Arch Linux, and Fedora/RHEL.
- Docker daemon registry trust store: `/etc/docker/certs.d/harbor.devops.lab/ca.crt`.

Optionally copies runtime-supplied `fullchain.pem` and `wildcard.key` into `/opt/docker/certs` with `0600` permissions on the private key. Never commit private keys to Git.
