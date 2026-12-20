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
| `firewall` | Inbound only on the tailnet, per machine | Inbound only what the laptop asked for, per machine |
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
so `ssh server-1` works once the laptop is on the tailnet. Infraflow never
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

Every machine gets its own nftables rules, inbound only; outbound stays
open. The rules come from three layers, the later one winning:

1. **What every machine accepts:** replies to its own traffic, loopback,
   ICMP and Tailscale's direct-connection port (41641/udp). Everything else
   is dropped.
2. **Defaults for the machine's kind**, in
   `services/platform/firewall/defaults/main.yml`:

   | Setting | Server default | Client default |
   | --- | --- | --- |
   | `firewall_tailnet_ports` | 22, 80, 443 over Tailscale | none |
   | `firewall_ssh_from` | `any` (until the first deploy is done) | `tailnet` |
   | `firewall_lan_ports` | none | none, plus KDE Connect's 1714-1764 when it is on |
   | `firewall_extra_rules` | none | none |

3. **The machine's own `lab.yml`**, under `settings:`. Anything set there
   replaces the default for that machine only.

On servers, packets for the tailnet address that arrive from the LAN are
dropped before Docker sees them, so a container port published on the
tailnet address (as nginx's are) answers only over Tailscale, even though
Docker's own rules sit outside this firewall. Publish container ports only on
`infraflow_listen_address`, never on `0.0.0.0`.

### Worked Example

server-1 also serves a game server on the tailnet, and only SSH over
Tailscale once it has joined:

```yaml
# labs/server-1/lab.yml
settings:
  firewall_ssh_from: tailnet
  firewall_tailnet_ports:          # replaces 22, 80, 443: list them all
    - {proto: tcp, port: "22"}
    - {proto: tcp, port: "80"}
    - {proto: tcp, port: "443"}
    - {proto: udp, port: "27015"}
```

laptop-1 shares files with phones on the home network (LocalSend):

```yaml
# labs/laptop-1/lab.yml
settings:
  firewall_lan_ports:
    - {proto: tcp, port: "53317"}
    - {proto: udp, port: "53317"}
```

For anything the lists cannot say, `firewall_extra_rules` takes raw nftables
lines, for example `ip saddr 192.0.2.0/24 tcp dport 8080 accept`.

### Check What Is Applied

Preview the change before it happens, then look at the live rules:

```sh
make deploy LAB=laptop-1 ARGS="--check --diff"   # shows the new /etc/nftables.conf
sudo nft list table inet infraflow                # on the machine: the rules in force
```

The deploy checks the new rules with `nft -c` before it loads them, so a typo
never takes the firewall down. SSH cannot be locked out by a port list: on a
server, port 22 stays open on the tailnet in the defaults, and on every
interface while `firewall_ssh_from: any`. If you replace
`firewall_tailnet_ports`, keep 22 in it.

## Desktop

KDE Plasma from Debian (`task-kde-desktop`), set up the way most people
want it:

- the SDDM login screen with the Breeze theme, booting straight to it,
- NetworkManager managing every network, with Plasma's network settings,
- the KDE portal, so Flatpak apps and file dialogs fit in.

Then the parts of a working desktop, each on or off in `desktop_features`:

| Feature | Default | What it installs or sets |
| --- | --- | --- |
| `audio` | on | PipeWire with PulseAudio and JACK support, Plasma's volume settings |
| `bluetooth` | on | BlueZ and Plasma's Bluetooth settings, started at boot |
| `printing` | on | CUPS with network printer discovery and Plasma's print manager |
| `fonts` | on | Noto (all scripts and color emoji), Liberation, DejaVu |
| `codecs` | on | GStreamer plugins and FFmpeg for audio and video |
| `video_acceleration` | on | VA-API drivers (Mesa, and Intel's on Intel machines) |
| `firmware_updates` | on | fwupd, shown in Discover |
| `power` | on | Power profiles; closing the lid suspends, docked or not |
| `wallet_unlock` | on | KWallet opens with the login password |

And the apps most people install, each on or off in `desktop_apps`:

| App | Default | Source |
| --- | --- | --- |
| `firefox` | on | Debian (`firefox-esr`) |
| `chromium` | off | Debian |
| `thunderbird` | off | Debian |
| `vlc` | on | Debian |
| `kdeconnect` | on | Debian; opens ports 1714-1764 in the firewall |
| `vscodium` | on | The VSCodium apt repository |
| `flatpak` | on | Debian, with Flathub added and Flatpak apps in Discover |
| `dev_tools` | on | Debian: `build-essential`, Python venv and `pipx` |

Anything else comes from Discover or Flathub. A lab's `desktop_features` or
`desktop_apps` replaces the whole list, so list every entry, as
`labs/laptop-1/lab.yml` does for the apps. `desktop_environment: none` skips
KDE and installs only the apps. `desktop_vscodium_extensions` installs
VSCodium extensions by their Open VSX id.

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
