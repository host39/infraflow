# Architecture

What Infraflow builds, how the repository is laid out and where each part
runs. The [interactive diagram](https://host39.github.io/infraflow/) shows
the same for the example lab.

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

## Guides

| Guide | Covers |
| --- | --- |
| [Getting Started](GETTING-STARTED.md) | First deploy, step by step |
| [DNS Providers](DNS-PROVIDERS.md) | Cloudflare, 1984 Hosting FreeDNS, FreeDNS at afraid.org, challenge delegation |
| [Tailscale](TAILSCALE.md) | Tailnet policy, auth keys, clients |
| [Secrets](SECRETS.md) | Where secrets live and how they reach the server |
| [Machine Setup](MACHINE-SETUP.md) | System basics, SSH, firewall, KDE desktop and apps |
| [Adding Services and Machines](ADDING-SERVICES.md) | New applications, new machines, platform services |
| [Updates](UPDATES.md) | Dependabot, cooldowns, vulnerability scans |
| [Leak Prevention](LEAK-PREVENTION.md) | Placeholders, checks, what to do after a leak |
| [Logos](LOGOS.md) | Where the diagram's product logos come from |
