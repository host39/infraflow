<!-- markdownlint-disable MD033 MD041 -->

<div align="center">

<img src="docs/brand/logo/svg/infraflow-icon.svg" width="88" height="88" alt="" />

# Infraflow

[![CI](https://github.com/host39/infraflow/actions/workflows/ci.yml/badge.svg)](https://github.com/host39/infraflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-38BDF8)](./LICENSE)
![Ansible](https://img.shields.io/badge/Ansible-15-38BDF8?logo=ansible&logoColor=white)
![Debian 13](https://img.shields.io/badge/Debian-13-38BDF8?logo=debian&logoColor=white)

</div>

**A private, security-first homelab you build one service at a time.**

One command on your laptop turns an empty Debian server into a lab with a
single nginx entry point, a real wildcard certificate, and Nextcloud as the
first application. Everything is reachable only over your Tailscale tailnet;
nothing listens on the internet.

**[Open the interactive diagram](https://host39.github.io/infraflow/)**
shows every machine, what runs on the host and what runs in Docker, and how
the parts talk to each other. Click a part to see what it is, its ports and
its connections; filter by kind of traffic. Offline, open
[`docs/diagram.html`](docs/diagram.html) from a clone in any browser.

The diagram is built from `labs/` and `services/` by `make diagram`, and CI
fails when it is out of date. It grows with the lab: more machines and
applications add panels and columns.

## Features

- **Nothing public**: every service listens on the server's tailnet address,
  and the firewall drops tailnet traffic that arrives from the LAN. Public DNS
  holds one wildcard record pointing at that private address.
- **Real certificates**: one Let's Encrypt wildcard certificate by DNS-01,
  renewed daily, so service names never show up in certificate logs.
  [lego](https://go-acme.github.io/lego/) is the small open-source program
  (like certbot) that requests the certificate and proves you own the domain
  with a temporary DNS record; nginx then serves it.
  Cloudflare works out of the box; other providers in
  [DNS providers](docs/DNS-PROVIDERS.md).
- **Modern TLS**: TLS 1.3 preferred, hybrid post-quantum key exchange
  (X25519MLKEM768), HSTS, and no answer at all for names the lab does not serve.
- **No secrets in git, not even encrypted**: SOPS and age keep them on the
  deployer ([secrets](docs/SECRETS.md)).
- **Pinned and slow on purpose**: images pinned by digest, tools by checksum,
  and updates wait 7 days after release unless they fix a security issue
  ([updates](docs/UPDATES.md)).
- **Tested for real**: CI deploys the whole stack onto a fresh machine with a
  test certificate authority, twice, and the second run must change nothing.
- **Leak checks**: gitleaks, a placeholder check and your own denylist keep
  real names out of the repository ([leak prevention](docs/LEAK-PREVENTION.md)).

## How It Is Organized

```text
labs/                     one folder per machine
  common/                 settings every lab shares, the deploy playbook
  server-1/lab.yml        what server-1 is and which services it runs
  laptop-1/lab.yml        the client, a KDE laptop
services/                 everything the lab runs
  platform/               what every server needs (Ansible roles)
    system/ ssh/ firewall/ tailscale/ docker/ desktop/
  applications/           what runs in Docker (Compose + service.yml)
    lego/ nginx/ nextcloud/
docs/                     guides, the diagram, logos, the brand icon
ci/                       checks, the deploy test, the diagram generator
```

A machine's `lab.yml` lists its services:

```yaml
kind: server
connection:
  host: 192.0.2.10
  user: admin
services:
  platform: [system, ssh, firewall, tailscale, docker]
  applications: [lego, nginx, nextcloud]
```

## What Runs Where

On each server, a few things run directly on the host and everything else
runs in Docker containers, as the Host and Docker areas in the diagram show.

| Where | What | Why there |
| --- | --- | --- |
| Host | Common tools, automatic security updates, SSH with keys only, nftables firewall | Part of the operating system |
| Host | Tailscale | Gives the server its tailnet address before any container starts |
| Host | Docker Engine | Runs the containers |
| Host | A systemd timer | Starts the lego container once a day to renew the certificate |
| Container | nginx | The single entry point, on the tailnet address |
| Container | lego | Runs for a few seconds when started, then exits |
| Container | Nextcloud (app and cron), PostgreSQL, Valkey | The application and what it needs |

## Get Started

[Getting started](docs/GETTING-STARTED.md) goes from an empty Debian 13 server
to Nextcloud at `https://cloud.lab.example.com`:

```sh
make setup      # Ansible, linters and pinned tools on the deployer
make secrets    # encrypted secrets in ~/.config/infraflow
make deploy     # build or update every machine (LAB=<name> for one)
```

Then add more: [adding services and machines](docs/ADDING-SERVICES.md).

## Docs

| Guide | Covers |
| --- | --- |
| [Getting Started](docs/GETTING-STARTED.md) | First deploy, step by step |
| [DNS Providers](docs/DNS-PROVIDERS.md) | Cloudflare, 1984 Hosting FreeDNS, FreeDNS at afraid.org, challenge delegation |
| [Tailscale](docs/TAILSCALE.md) | Tailnet policy, auth keys, clients |
| [Secrets](docs/SECRETS.md) | Where secrets live and how they reach the server |
| [Machine Setup](docs/MACHINE-SETUP.md) | System basics, SSH, firewall, KDE desktop and apps |
| [Adding Services and Machines](docs/ADDING-SERVICES.md) | New applications, new machines, platform services |
| [Updates](docs/UPDATES.md) | Dependabot, cooldowns, vulnerability scans |
| [Leak Prevention](docs/LEAK-PREVENTION.md) | Placeholders, checks, what to do after a leak |
| [Logos](docs/LOGOS.md) | Where the diagram's product logos come from |

## Checks

| Command | What it checks |
| --- | --- |
| `make lint` | yamllint, ansible-lint, shellcheck, zizmor, Compose files |
| `make leaks` | gitleaks over history and files, placeholder check |
| `make images` | Trivy scan of every pinned image |
| `make diagram-check` | The committed diagram matches `labs/` and `services/` |
| `make test` | Full deploy on a throwaway machine with a test CA (CI runs it) |

## License

[MIT](LICENSE)
