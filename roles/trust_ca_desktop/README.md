# Role: trust_ca_desktop

Installs the public DevOps Lab Root CA certificate on operator desktop workstations:

- **macOS (`Darwin`):**
  - Imports into `/Library/Keychains/System.keychain` (`security add-trusted-cert -d -r trustRoot`), which automatically covers Safari, Chrome, Brave, Edge, and Docker Desktop.
  - Copies the public certificate to `~/certs/root-ca.crt` for CLI tools (`curl`, `openssl`, custom scripts).
  - Writes `/Applications/Firefox.app/Contents/Resources/distribution/policies.json` when Firefox is installed.
- **Windows:**
  - Imports into `LocalMachine\Root` via `ansible.windows.win_certificate_store`, which automatically covers Chrome, Edge, Brave, and Docker Desktop.
  - Writes `C:\Program Files\Mozilla Firefox\distribution\policies.json` when Firefox is installed.

For Linux desktops (Debian/Ubuntu, Fedora/RHEL, Arch Linux), use `roles/trust_ca` with `trust_ca_configure_browsers: true`.

Never commit private keys to Git; this role distributes only the public Root CA certificate.
