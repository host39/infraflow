# Architecture

What Infraflow builds, how the repository is laid out and where each part
runs. The [interactive diagram](https://host39.github.io/infraflow/) shows
the same for the example lab.

## Features

- **Nothing public**: every service listens on the server's tailnet address,
  and the firewall drops tailnet traffic that arrives from the LAN. Public DNS
  holds one wildcard record pointing at that private address. The one exception
  is [Headscale](HEADSCALE.md), alone on a machine of its own.
- **Real certificates**: one Let's Encrypt wildcard certificate by DNS-01,
  renewed daily, so service names never show up in certificate logs.
  [lego](https://go-acme.github.io/lego/) is the small open-source program
  (like certbot) that requests the certificate and proves you own the domain
  with a temporary DNS record; nginx then serves it.
  Cloudflare works out of the box; other providers in
  [DNS providers](DNS-PROVIDERS.md).
- **Modern TLS**: TLS 1.3 preferred, hybrid post-quantum key exchange
  (X25519MLKEM768), HSTS, and no answer at all for names the lab does not serve.
- **No secrets in git, not even encrypted**: SOPS and age keep them on the
  deployer ([secrets](SECRETS.md)).
- **Pinned and slow on purpose**: images pinned by digest, tools by checksum,
  and updates wait 7 days after release unless they fix a security issue
  ([updates](UPDATES.md)).
- **Tested for real**: CI deploys the whole stack onto a fresh machine with a
  test certificate authority, twice, and the second run must change nothing.
- **Leak checks**: gitleaks, a placeholder check and your own denylist keep
  real names out of the repository ([leak prevention](LEAK-PREVENTION.md)).

## How It Is Organized

```text
main.yml                  START HERE: every machine, every step, in order
inventory.yml             the machines, servers or clients, and how to reach them
labs/
  common.yml              settings every machine shares
  cloud-1/lab.yml         every setting of cloud-1, the small public server
  server-1/lab.yml        every setting of server-1, the home server
  laptop-1/lab.yml        every setting of laptop-1, the KDE laptop
services/
  platform/               what runs on the host; one task file each
    secrets/ system/ hardening/ ssh/ firewall/ tailscale/ docker/ startup/ desktop/
  applications/           what runs in Docker
    deploy.yml            how every application is deployed
    check.yml off.yml     checks before a deploy; what happens to one that is off
    lego/ nginx/          the certificate and the entry point, always on
    <name>/               one folder per application: service.yml, compose.yaml
docs/                     guides, the diagram, logos, the brand icon
ci/                       checks, the deploy test, the diagram generator
```

To follow what happens on a machine, read its play in `main.yml` from top to
bottom. Each step imports one file, and each file starts with a list of what
it does on the machine. Its settings are all in `labs/common.yml` and its own
`lab.yml`; nothing else sets a value. `make steps` lists every task in order
and `make plan` shows what would change.

## What Runs Where

On each server, a few things run directly on the host and everything else
runs in Docker containers, as the Host and Docker areas in the diagram show.

| Where | What | Why there |
| --- | --- | --- |
| Host | Common tools, automatic security updates, SSH with keys only, nftables firewall | Part of the operating system |
| Host | Tailscale | Gives the server its tailnet address before any container starts |
| Host | Docker Engine | Runs the containers |
| Host | A systemd service | Starts the applications one after another at boot, so a small server is not overloaded, and stops them cleanly at shutdown |
| Host | A systemd timer | Starts the lego container once a day to renew the certificate |
| Container | nginx | The single entry point, on the tailnet address |
| Container | lego | Runs for a few seconds when started, then exits |
| Container | The applications, each with its own database and cache | Each is separate from the others and has a switch in `lab.yml` |

## Applications

Each has a switch under `applications` in
[`labs/server-1/lab.yml`](../labs/server-1/lab.yml). `true` is on; `false`
means no containers, no site and no secrets.

| Application | Address | What it is |
| --- | --- | --- |
| [Nextcloud](../services/applications/nextcloud) | `cloud` | Files, calendars and contacts |
| [Immich](../services/applications/immich) | `photos` | Photo and video backup with search |
| [Jellyfin](../services/applications/jellyfin) | `videos` | Films and series, behind the [VPN container](VPN.md) |
| [Navidrome](../services/applications/navidrome) | `music` | Your music, for the browser and Subsonic apps |
| [Audiobookshelf](../services/applications/audiobookshelf) | `audiobooks` | Audiobooks and podcasts |
| [InfluxDB](../services/applications/influxdb) | `influxdb` | The history of Home Assistant's sensors |
| [Home Assistant](../services/applications/homeassistant) | `home` | Lights, heating, sensors and automations |
| [PeerTube](../services/applications/peertube) | `peertube` | Your own video site |
| [Ente](../services/applications/ente) | `ente`, `ente-api`, `ente-storage`, `ente-albums` | Photos, encrypted before they leave the device |
| [Paperless-ngx](../services/applications/paperless) | `documents` | Scans and documents, read and searchable |
| [Joplin Server](../services/applications/joplin) | `notes` | Keeps the Joplin note apps in step |
| [Linkwarden](../services/applications/linkwarden) | `links` | Bookmarks with a saved copy of each page |
| [Euro-Office](../services/applications/eurooffice) | `office` | Edits the documents in Nextcloud, together |
| [Syncthing](../services/applications/syncthing) | `sync`, port 22000 | The same folders on all your devices |
| [Samba](../services/applications/samba) | port 445 | Network folders for each person |
| [EteSync](../services/applications/etesync) | `etesync` | Encrypted calendars, contacts and tasks |
| [Vaultwarden](../services/applications/vaultwarden) | `passwords` | Passwords, for the Bitwarden apps |
| [Radicale](../services/applications/radicale) | `calendar` | Calendars and contacts, as plain files |
| [Kanboard](../services/applications/kanboard) | `boards` | Projects as boards with cards |
| [Firefly III](../services/applications/firefly) | `finance`, `finance-import` | Your money, with an importer for bank files |
| [Metabase](../services/applications/metabase) | `metabase` | Charts and questions over databases |
| [SparkyFitness](../services/applications/sparkyfitness) | `fitness` | Food, exercise and measurements |
| [Gitea](../services/applications/gitea) | `git`, port 2222 | Git repositories, issues and pull requests |
| [Authelia](../services/applications/authelia) | `auth` | One sign-in with a second factor for other sites |

The address is the name in front of `.lab.example.com`. A port answers on the
server's tailnet address.

These are included but off until you switch them on; the diagram shows them
apart from the others, with the setting that turns each on:

| Application | Address | What it is |
| --- | --- | --- |
| [Homer](../services/applications/homer) | `start` | A start page with a link to every site |
| [Glances](../services/applications/glances) | `glances` | What the server is doing right now |
| [Watchtower](../services/applications/watchtower) | none | Updates containers by itself |
| [MySQL](../services/applications/mysql) | none | A database for things you add |

[Headscale](HEADSCALE.md) runs on cloud-1, with its switch in
[`labs/cloud-1/lab.yml`](../labs/cloud-1/lab.yml).

## Guides

| Guide | Covers |
| --- | --- |
| [Getting Started](GETTING-STARTED.md) | First deploy, step by step |
| [DNS Providers](DNS-PROVIDERS.md) | Cloudflare, 1984 Hosting FreeDNS, FreeDNS at afraid.org, challenge delegation |
| [Tailscale](TAILSCALE.md) | Tailnet policy, auth keys, clients |
| [Headscale](HEADSCALE.md) | Your own coordination server on cloud-1, and moving to it |
| [Secrets](SECRETS.md) | Where secrets live and how they reach the server |
| [Security Hardening](SECURITY-HARDENING.md) | Firewall both ways, SSH, updates, kernel, audit log, containers, laptop |
| [Machine Setup](MACHINE-SETUP.md) | System basics, SSH, firewall, KDE desktop and apps |
| [Adding Services and Machines](ADDING-SERVICES.md) | New applications, new machines, platform services |
| [VPN](VPN.md) | Sending an application's internet traffic through a VPN |
| [Updates](UPDATES.md) | Dependabot, the release wait, vulnerability scans |
| [Leak Prevention](LEAK-PREVENTION.md) | Placeholders, checks, what to do after a leak |
| [Logos](LOGOS.md) | Where the diagram's product logos come from |
