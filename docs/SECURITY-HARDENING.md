# Security Hardening

The example machines start locked down: server-1 takes nothing from the
internet and little from the LAN, and the laptop takes nothing at all. cloud-1
is set up like server-1, except that the internet reaches two ports: 443 for
[Headscale](HEADSCALE.md), and SSH. Each
measure below is a setting in `labs/common.yml` or the machine's `lab.yml`,
with the step in `main.yml` that applies it and how to loosen it.

## At a Glance

| Measure | server-1 | laptop-1 | Step |
| --- | --- | --- | --- |
| Inbound firewall, default drop | Tailnet: 22, 80, 443 and the ports of Samba, Syncthing and Gitea; LAN: SSH until you close it | KDE Connect, mDNS answers | Firewall |
| Outbound firewall, default drop | web, DNS, NTP, Tailscale | Also SSH, mail, printing, KDE Connect, calls | Firewall |
| Published ports answer only over Tailscale | Yes | No ports published | Firewall |
| SSH keys only, no root, no forwarding, PQ key exchange | Yes | Client entries only | SSH |
| Failed SSH logins penalized, LAN SSH rate limited | Yes | No SSH server | SSH, Firewall |
| Security updates install by themselves | Yes, reboot at 04:30 when needed | Yes, KDE asks to reboot | Hardening |
| Kernel settings (sysctl) | Yes | Yes | Hardening |
| AppArmor enforced | Yes | Yes | Hardening |
| Audit log (auditd) | Yes | Yes | Hardening |
| Unused services masked | Discovery, printing, Bluetooth, modems | None | Hardening |
| Lynis installed for `make audit` | Yes | Yes | Hardening |
| Root disk encryption | Your choice at install | Warned when missing | Hardening |
| Containers: no new privileges, dropped capabilities | Yes | No Docker | Docker, applications |
| Screen lock after 5 minutes and on resume | No desktop | Yes | Desktop |
| Flatpak apps kept from the whole file system | No desktop | Yes | Desktop |

Preview any change with `make plan LAB=<machine>`; run `make audit` for
Lynis's findings on the machines.

## Firewall

**Inbound** is dropped except replies, loopback, ICMP, DHCP, Tailscale's
direct port (41641/udp) and what `firewall_tailnet_ports`,
`firewall_ssh_from_lan` and `firewall_lan_ports` open
([machine setup](MACHINE-SETUP.md#firewall)). SSH from the LAN accepts at
most 10 new connections a minute per burst of 20. Packets for the tailnet
address that arrive from the LAN are dropped before Docker sees them, so the
ports nginx publishes on that address answer only over Tailscale, even though
Docker writes its own rules.

**Outbound** from the machine itself is dropped too
(`firewall_outbound: drop`), except anything to the tailnet and the kinds of
traffic in `firewall_allow_out`:

| Name | Allows | Needed for |
| --- | --- | --- |
| `web` | TCP 80 and 443, UDP 443 | apt, image pulls, Let's Encrypt, Tailscale's coordination and relays, browsing |
| `dns` | UDP 53, TCP 53 and 853 | Name lookups, DNS over TLS |
| `ntp` | UDP 123 | Clock sync |
| `tailscale` | UDP from 41641, UDP 3478 | Direct tailnet connections, STUN |
| `ssh` | TCP 22 | SSH to machines not yet on the tailnet, git over SSH |
| `mail` | TCP 465, 587, 993 | Thunderbird or another mail app |
| `mdns` | UDP 5353, both ways | Finding printers and other devices on the LAN |
| `printing` | TCP 631 and 9100 | Printing to network printers |
| `kdeconnect` | TCP and UDP 1714-1764 | KDE Connect with your phone |
| `calls` | UDP 1024-65535 | Video and voice calls in the browser and apps |

Containers' own traffic goes through Docker's forward path and is not
limited here. To loosen it, add a name to `firewall_allow_out`, add raw
nftables lines to `firewall_extra_out_rules` (for example
`tcp dport 5432 ip daddr 192.0.2.20 accept`), or set
`firewall_outbound: accept` to let everything out.

## SSH

`services/platform/ssh/sshd.conf.j2`: keys only, no root login, only
`ssh_allow_users`, no agent, X11 or socket forwarding, no tunnels,
`mlkem768x25519-sha256` key exchange, at most 3 tries and 4 sessions per
connection, idle connections dropped after 10 minutes. OpenSSH's own
penalties (`PerSourcePenalties`) shut out addresses that keep failing, which
is why there is no fail2ban. To loosen: `ssh_allow_forwarding: true` for
`ssh -L`, `-R` and `-D`; `ssh_kex_algorithms: []` for clients older than
OpenSSH 9.9.

## Updates and Reboots

Security updates install every day (`hardening_update_origins`). A server
reboots at `hardening_auto_reboot_time` when an update needs it, and never
while someone is logged in. A laptop never reboots by itself
(`hardening_auto_reboot: false`). To also take Debian's point-release
updates, add `"origin=Debian,codename=${distro_codename}-updates"` to the
list. Docker images do not update this way: Dependabot proposes them after a
cooldown ([updates](UPDATES.md)).

## Kernel Settings

`hardening_sysctl` in `labs/common.yml`, one line each with what it stops:
hidden kernel addresses and log, no kexec, no unprivileged BPF, debugging only
of a process's own children, no SysRq, no ICMP redirects or source routing,
protected files in shared folders. Delete a line, or set the whole map again
in a machine's `lab.yml`, to change it. User namespaces stay on because
Flatpak, Chromium and rootless containers need them.

## AppArmor and the Audit Log

AppArmor stays on (`hardening_apparmor`), so Debian's profiles and Docker's
`docker-default` profile are enforced. auditd (`hardening_audit`) records
changes to accounts, sudo, SSH, the firewall, Docker, apt sources and the
clock, kernel module loads, and commands run as root by a logged-in user
(`services/platform/hardening/audit.rules`). Read it with
`sudo ausearch -k identity` (or `privilege`, `sshd`, `firewall`, `docker`,
`root-commands`). Set `hardening_audit: false` to skip it.

## Unused Services

`hardening_disabled_services` lists services that are stopped and masked
when installed: on the server, Avahi, CUPS, Bluetooth and ModemManager. To
bring one back, remove it from the list and run
`sudo systemctl unmask <name>` on the machine.

## Containers

`/etc/docker/daemon.json` turns on `no-new-privileges` for every container,
turns off the userland proxy, and stops containers on Docker's default bridge
from talking to each other. Each application's `compose.yaml` also drops
every Linux capability and adds back only what its entrypoint needs, and
nginx, lego, PostgreSQL and Valkey run with a read-only root file system.
Only nginx publishes ports, on the tailnet address. No container gets the
Docker socket. A new application should follow the same pattern
([adding services](ADDING-SERVICES.md#composeyaml-rules)).

## Laptop

- **Disk encryption:** the deploy warns when `/` is not on a LUKS volume.
  It cannot encrypt an installed system: reinstall Debian with "Guided, use
  entire disk and set up encrypted LVM".
- **Screen lock:** after `desktop_lock_minutes` idle and on resume
  (`/etc/xdg/kscreenlockerrc`). Users can change it in System Settings.
- **Flatpak:** no app gets the folders in `desktop_flatpak_deny` (the whole
  file system and the system folders), whatever it asks for; apps open files
  through the file picker instead. Remove an entry to allow it again, or use
  Flatseal for one app.

## Checking

```sh
make audit LAB=server-1                    # Lynis findings and hardening index
sudo nft list table inet infraflow         # the firewall rules in force
sudo sshd -T | grep -iE 'kex|forward|root' # SSH settings in force
sudo ausearch -k sshd --start today        # changes to the SSH settings today
```

CI runs Lynis on its test deploy and prints the hardening index.
