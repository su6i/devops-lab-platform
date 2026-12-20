# Local Vagrant Lab

This Vagrant environment mirrors the `inventories/vagrant/hosts.ini` topology on a private host-only network (`192.168.56.0/24`) for testing Ansible roles and playbooks locally before deploying to Proxmox.

## Profiles

Set `LAB_PROFILE` to choose between two footprints:

| Profile | Machines | Approx. RAM |
| --- | --- | --- |
| `light` (default) | `infra`, `pki-intermediate`, `pki-root`, `swarm-manager01`, `swarm-worker01` | ~6.5 GB |
| `full` | All `light` nodes plus `harbor`, `gitlab`, `runner01` | ~16.5 GB |

## Providers

Both `libvirt` and `virtualbox` providers are configured with `debian/trixie64`.

## Usage

Start the default `light` profile:

```bash
cd vagrant
vagrant up
```

Start the `full` profile:

```bash
cd vagrant
LAB_PROFILE=full vagrant up
```

Run an Ansible check against the local inventory:

```bash
ansible-playbook playbooks/site.yml -i inventories/vagrant/hosts.ini --check
```

Destroy the lab VMs:

```bash
cd vagrant
vagrant destroy -f
```
