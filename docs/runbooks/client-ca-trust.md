# Runbook: Client CA Trust (Multi-OS, Browsers, and Docker Desktop)

This runbook explains how to trust the public **DevOps Lab Root CA** certificate (`root-ca.crt`) on operator workstations and Linux desktops so HTTPS services (`*.devops.lab`) and the internal Harbor registry (`harbor.devops.lab`) work without TLS warnings.

> Never copy or distribute any private key (`root-ca.key`, `wildcard.key`). Distribute only the public certificate `root-ca.crt`.

## Automated Trust Matrix

| Platform | System Store | Browsers | Docker | Ansible Role |
| --- | --- | --- | --- | --- |
| macOS (`Darwin`) | `/Library/Keychains/System.keychain` | Safari, Chrome, Brave, Edge (inherit System keychain); Firefox (`/Applications/Firefox.app/Contents/Resources/distribution/policies.json`) | Docker Desktop inherits System keychain | `roles/trust_ca_desktop` |
| Windows | `LocalMachine\Root` | Chrome, Edge, Brave (inherit OS store); Firefox (`C:\Program Files\Mozilla Firefox\distribution\policies.json`) | Docker Desktop inherits Windows Root store | `roles/trust_ca_desktop` |
| Debian / Ubuntu | `/usr/local/share/ca-certificates/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |
| Fedora / RHEL | `/etc/pki/ca-trust/source/anchors/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |
| Arch Linux | `/etc/ca-certificates/trust-source/anchors/` | Firefox (`/etc/firefox/policies/policies.json`); Chrome/Chromium/Brave/Edge (`~/.pki/nssdb` via `certutil`) | `/etc/docker/certs.d/harbor.devops.lab/ca.crt` | `roles/trust_ca` (`trust_ca_configure_browsers: true`) |

## Automated Installation via Ansible

### macOS or Windows Workstations

```bash
ansible-playbook -i <INVENTORY> playbooks/trust-ca-desktop.yml
```

### Linux Desktops (with Browser Trust Enabled)

On Linux servers, `trust_ca_configure_browsers` defaults to `false`. On Linux developer workstations, enable it:

```bash
ansible-playbook -i <INVENTORY> playbooks/site.yml --tags pki -e trust_ca_configure_browsers=true
```

## Manual Fallback Instructions

### macOS

```bash
sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain /path/to/root-ca.crt
```

Restart Safari, Chrome, Brave, Edge, and Docker Desktop. For Firefox, place `policies.json` in `/Applications/Firefox.app/Contents/Resources/distribution/policies.json` with `Certificates.ImportEnterpriseRoots: true`.

### Windows (PowerShell as Administrator)

```powershell
Import-Certificate -FilePath "C:\Temp\devops-lab-root-ca.crt" -CertStoreLocation "Cert:\LocalMachine\Root"
```

Restart Chrome, Edge, Brave, and Docker Desktop. For Firefox, place `policies.json` in `C:\Program Files\Mozilla Firefox\distribution\policies.json` with `Certificates.ImportEnterpriseRoots: true`.

### Debian / Ubuntu

```bash
sudo cp /path/to/root-ca.crt /usr/local/share/ca-certificates/devops-lab-root-ca.crt
sudo update-ca-certificates
```

### Fedora / RHEL

```bash
sudo cp /path/to/root-ca.crt /etc/pki/ca-trust/source/anchors/devops-lab-root-ca.crt
sudo update-ca-trust extract
```

### Arch Linux

```bash
sudo cp /path/to/root-ca.crt /etc/ca-certificates/trust-source/anchors/devops-lab-root-ca.crt
sudo trust extract-compat
```

### Linux Chrome / Chromium / Brave / Edge (NSS Database)

```bash
certutil -N --empty-password -d sql:$HOME/.pki/nssdb
certutil -A -d sql:$HOME/.pki/nssdb -n "DevOps Lab Root CA" -t "C,," -i /path/to/root-ca.crt
```

### Linux Firefox

Create `/etc/firefox/policies/policies.json`:

```json
{
  "policies": {
    "Certificates": {
      "ImportEnterpriseRoots": true,
      "Install": ["/usr/local/share/ca-certificates/devops-lab-root-ca.crt"]
    }
  }
}
```

### Docker Daemon / Docker Desktop

- **Linux Docker Engine:** copy `root-ca.crt` to `/etc/docker/certs.d/harbor.devops.lab/ca.crt` (no daemon restart required for registry CA files).
- **Docker Desktop (macOS / Windows):** inherits the OS trust store automatically; restart Docker Desktop after importing the Root CA.

## Verification

1. Verify HTTPS trust with `curl`:

```bash
curl -fsSI https://harbor.devops.lab
```

2. Verify Docker registry login:

```bash
docker login harbor.devops.lab
```

3. Verify Firefox recognizes enterprise policies by visiting `about:policies` in the address bar.
