# Role: chrony

Configures Chrony as an NTP server on `infra` and as an NTP client on all other lab nodes.
Includes a bootstrap-safe clock sync step before running APT if `chronyd` is not yet installed.
