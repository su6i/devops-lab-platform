# Role: pki

Prepares the two-tier OpenSSL ECDSA P-384 (`secp384r1` / `sha384`) PKI workspace under `/opt/pki`.
Deploys Jinja2 templates for:

- `openssl-root.cnf` (offline Root CA, `pathlen:1`)
- `openssl-intermediate.cnf` (Intermediate CA, `pathlen:0`)
- `openssl-server.cnf` (wildcard server certificate for `devops.lab` and `*.devops.lab`)

No private keys are ever generated or committed inside this repository.
