<!-- markdownlint-disable MD033 MD041 -->

<div align="center">

<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo/svg/infraflow-logo-dark.svg" />
    <img src="docs/brand/logo/svg/infraflow-logo.svg" alt="Infraflow" width="320" />
  </picture>
</h1>

[![CI](https://github.com/host39/infraflow/actions/workflows/ci.yml/badge.svg)](https://github.com/host39/infraflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-38BDF8)](./LICENSE)
[![Ansible](https://img.shields.io/badge/Ansible-15-EE0000?logo=ansible&logoColor=white)](https://www.ansible.com/)
[![Debian](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)](https://www.debian.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tailscale](https://img.shields.io/badge/Tailscale-tailnet-242424?logo=tailscale&logoColor=white)](https://tailscale.com/)
[![nginx](https://img.shields.io/badge/nginx-1.30-009639?logo=nginx&logoColor=white)](https://nginx.org/)
[![Let's Encrypt](https://img.shields.io/badge/Let's_Encrypt-wildcard-003A70?logo=letsencrypt&logoColor=white)](https://letsencrypt.org/)
[![Nextcloud](https://img.shields.io/badge/Nextcloud-35-0082C9?logo=nextcloud&logoColor=white)](https://nextcloud.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
![KDE](https://img.shields.io/badge/KDE-Plasma-1D99F3?logo=kde&logoColor=white)

</div>

Infraflow builds a private, security-first homelab from a few text files: one
command on your laptop turns an empty Debian server into a lab with a single
nginx entry point, a real wildcard certificate and the
[applications you switch on](docs/ARCHITECTURE.md#applications), reachable only
over your Tailscale tailnet.

The name says how it works: infrastructure flows one way, from the files in
git, through the checks, to the machines. Nothing is changed by hand on a
server, so every machine can be rebuilt from the same files.

<div align="center">

## Start Here

| Step | What to do |
| --- | --- |
| 1. Read [`main.yml`](main.yml) | Every machine and every step, in the order it happens; each step names the file that does it |
| 2. Edit [`labs/<machine>/lab.yml`](labs/server-1/lab.yml) | Every setting of that machine; [`labs/common.yml`](labs/common.yml) holds the shared ones |
| 3. Run `make plan`, then `make deploy` | See what would change on the machine, then change it |

</div>

```sh
make setup                  # Ansible, linters and pinned tools on the deployer
make secrets                # encrypted secrets in ~/.config/infraflow, never in git
make steps                  # every task of main.yml, in order
make plan LAB=server-1      # what would change on server-1, changing nothing
make deploy LAB=server-1    # do it (TAGS=firewall for one step)
```

The [interactive diagram](https://host39.github.io/infraflow/) (or
`docs/diagram.html` from a clone) shows the result, and
[Getting Started](docs/GETTING-STARTED.md) goes from an empty server to
Nextcloud.

Every service listens only on the server's tailnet address, except optional
[Headscale](docs/HEADSCALE.md) on a small public server of its own. The host runs
the operating system, SSH, the firewall, Tailscale and Docker; nginx, lego
and the applications run in containers ([Architecture](docs/ARCHITECTURE.md)).

## For Developers

- See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for features, layout and what runs where.
- See [MACHINE-SETUP.md](docs/MACHINE-SETUP.md), [SECRETS.md](docs/SECRETS.md), [TAILSCALE.md](docs/TAILSCALE.md), [HEADSCALE.md](docs/HEADSCALE.md), [VPN.md](docs/VPN.md), [DNS-PROVIDERS.md](docs/DNS-PROVIDERS.md) and [UPDATES.md](docs/UPDATES.md) for each part.
- See [SECURITY-HARDENING.md](docs/SECURITY-HARDENING.md) for what is locked down and how to loosen each part.
- See [DEV.md](docs/DEV.md) for checks and the diagram, [LEAK-PREVENTION.md](docs/LEAK-PREVENTION.md) before publishing anything.
- See [CLAUDE.md](CLAUDE.md) for AI assistants.

## License

[MIT](LICENSE)

The Infraflow™ name and logo are trademarks of this project and are not covered by the license. See [TRADEMARKS.md](TRADEMARKS.md) before using them anywhere else.
