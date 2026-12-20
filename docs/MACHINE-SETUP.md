# Machine Setup

What the deploy does to every machine, server or laptop, before any
application: the operating system basics, SSH, the firewall and, on a
laptop, the desktop. Each part is a platform service in
`services/platform/<name>/`; a machine turns it on by listing it in its
`lab.yml` and changes it with `settings:`.

| Service | Servers | Clients |
| --- | --- | --- |
| `system` | Yes | Yes |
| `ssh` | Hardens the SSH server | Adds an SSH entry per server |
| `firewall` | Inbound only on the tailnet | Inbound only what the laptop asked for |
| `tailscale` | Yes | Yes |
| `docker` | Yes | No |
| `desktop` | No | KDE Plasma and common apps |

The example labs use them all: `labs/server-1/lab.yml` and
`labs/laptop-1/lab.yml`. Everything here targets Debian 13.

## System

Every machine gets:

- its hostname (the lab's folder name) and a matching `/etc/hosts` line,
- a time zone, a locale and clock sync with `systemd-timesyncd`,
- CPU microcode updates on real hardware,
- automatic security updates (`unattended-upgrades`),
- AppArmor's tools, and the shell tools most people want: vim, git, make,
  htop, tmux, jq, ripgrep, fd, tree, rsync, zip, lsof, dig and more.

| Setting | Default | Notes |
| --- | --- | --- |
| `system_hostname` | the lab name | Empty leaves the hostname alone |
| `system_timezone` | `Etc/UTC` | For example `Europe/Berlin` |
| `system_locale` | `en_US.UTF-8` | |
| `system_ntp` | `true` | Turn off where chrony or ntpsec already runs |
| `system_microcode` | `true` | Skipped in virtual machines |
| `system_tools` | the list above | Replace the list to change it |
| `system_extra_packages` | `[]` | More Debian packages, for one machine or all |

## SSH

**Servers.** Logins take a key only: no passwords, no root, and only the
users in `ssh_allow_users` (the deploy user by default). Key exchange accepts
post-quantum hybrids only (`mlkem768x25519-sha256` and `sntrup761x25519`),
which every OpenSSH from 9.9 on supports; set `ssh_kex_algorithms: []` to
allow older clients.

The deploy checks before it changes anything that it logs in with a key, as
an allowed user who has an authorized key, so it cannot lock itself out.
Copy your key first:

```sh
ssh-copy-id admin@192.0.2.10
```

**Clients.** `~/.ssh/config` gets one entry per server, by its tailnet name,
so `ssh server-1` works once the laptop is on the tailnet. infraflow never
creates or copies keys: they stay yours. A hardware security key is the
strongest choice:

```sh
ssh-keygen -t ed25519-sk      # with a FIDO2 key
ssh-keygen -t ed25519         # without one; set a passphrase
```

| Setting | Default | Notes |
| --- | --- | --- |
| `ssh_allow_users` | the deploy user | Servers; empty allows every account with a key |
| `ssh_kex_algorithms` | post-quantum hybrids | Servers and the client entries |
| `ssh_client_user` | the deploy user | Clients: whose `~/.ssh/config` |

## Firewall

nftables, inbound only; outbound stays open. Both kinds accept replies,
loopback, ICMP and Tailscale's direct-connection port.

- **Servers** answer SSH, HTTP and HTTPS on the tailnet, and SSH on every
  interface while `firewall_ssh_from: any` (the first deploy). Packets for the
  tailnet address that arrive from the LAN are dropped.
- **Clients** answer nothing else, except the ports their apps need: KDE
  Connect's when the desktop has it on, and `firewall_lan_ports`.

| Setting | Default | Notes |
| --- | --- | --- |
| `firewall_ssh_from` | `any` | Servers: set `tailnet` after the first deploy |
| `firewall_lan_interfaces` | `en*`, `eth*`, `wl*` | Interfaces facing the LAN |
| `firewall_lan_ports` | `[]` | Extra inbound ports, as `{proto: tcp, port: "8080"}` |

## Desktop

KDE Plasma (Debian's `task-kde-desktop`) and the apps most people install,
each on or off:

| App | Default | Source |
| --- | --- | --- |
| `firefox` | on | Debian (`firefox-esr`) |
| `chromium` | off | Debian |
| `thunderbird` | off | Debian |
| `libreoffice` | on | Debian |
| `vlc` | on | Debian |
| `keepassxc` | on | Debian |
| `kdeconnect` | on | Debian; opens ports 1714-1764 in the firewall |
| `vscodium` | on | The VSCodium apt repository |
| `flatpak` | on | Debian, with Flathub added |
| `dev_tools` | on | Debian: `build-essential`, Python venv and `pipx` |

Set `desktop_apps` in the laptop's `settings:`. A lab's setting replaces the
whole list, so list every app, as `labs/laptop-1/lab.yml` does.
`desktop_environment: none` skips KDE and installs only the apps.
`desktop_vscodium_extensions` installs VSCodium extensions by their Open VSX
id.

## Deploy a Laptop

The laptop is a lab like the server: `make deploy` builds both, and
`make deploy LAB=laptop-1` builds only the laptop. In the example the laptop
is also the deployer, so its `lab.yml` has `host: localhost` and
`ansible_connection: local`; a second laptop gets its LAN or tailnet address
instead. `make deploy` asks for the sudo password once (`ASK_SUDO=0` skips
the question where sudo needs none), so use the same sudo password on every
machine or deploy them one at a time with `LAB=`. Settings, dotfiles and files
of your own (bookmarks, themes, Wi-Fi) are not part of this: they are
personal, and personal data stays out of the repository.
