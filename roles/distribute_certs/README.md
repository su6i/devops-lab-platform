# Role: distribute_certs

Securely fetches the wildcard TLS `fullchain.pem`, `root-ca.crt`, and `wildcard.key` directly from the Intermediate CA node into memory (`no_log: true` for private key operations) and distributes them to Harbor, GitLab, and Swarm manager nodes under `/etc/ssl/devops-lab` with `0600` permissions on the private key.
