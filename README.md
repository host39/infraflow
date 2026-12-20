# infraflow

A small, security-first homelab you build one step at a time. One command on
your own machine sets up a server with internal DNS, a single nginx entry
point with a real wildcard certificate, and Nextcloud as the first service.
Everything is reachable only over your Tailscale tailnet; nothing is exposed
to the internet.

![Infrastructure diagram](docs/infrastructure.svg)

The diagram is generated from the example inventory and the service folders
(`make diagram`), and CI fails when it is out of date.

## What You Get

| Part | Tool | Where |
| --- | --- | --- |
| Provisioning | Ansible, run from your laptop (the deployer) | `playbooks/`, `roles/` |
| Private network | Hosted Tailscale | `roles/tailscale` |
| Lab DNS | CoreDNS, records generated from the enabled services | `roles/dns` |
| Certificates | lego, one Let's Encrypt wildcard certificate by DNS-01 | `roles/certs` |
| Entry point | nginx, TLS 1.3 preferred, hybrid post-quantum key exchange | `roles/proxy` |
| Services | Docker Compose, images pinned by digest | `services/` |
| Secrets | SOPS + age, kept on the deployer, never in git | `scripts/make-secrets.py` |
| Firewall | nftables: inbound only on the tailnet | `roles/base` |

## Quick Start

1. Read [getting started](docs/getting-started.md): it goes from an empty
   Debian 13 server to Nextcloud at `https://cloud.lab.example.com`.
2. Pick a DNS provider for the certificate: [DNS providers](docs/dns-providers.md).
3. Add more services later: [adding a service](docs/adding-a-service.md).

```sh
make setup      # Ansible, linters and pinned tools on the deployer
make secrets    # encrypted secrets in ~/.config/infraflow
make deploy     # build or update the server
```

## Principles

- **Nothing public.** Services listen on the server's tailnet address only.
  Public DNS holds no lab records, only the short-lived certificate challenge.
- **No secrets in git, not even encrypted.** The deployer keeps them in
  `~/.config/infraflow` ([secrets](docs/secrets.md)).
- **Pinned and slow on purpose.** Images and tools are pinned; updates wait 7
  days after release unless they fix a security issue ([updates](docs/updates.md)).
- **Plain to read.** Each role does one thing; each service is one folder.

## Checks

| Command | What it checks |
| --- | --- |
| `make lint` | yamllint, ansible-lint, shellcheck, zizmor, compose files |
| `make leaks` | gitleaks over history and files, placeholder check |
| `make images` | Trivy scan of every pinned image |
| `make diagram-check` | The committed diagram matches the config |
| `make test` | Full deploy on a throwaway machine with a test CA (CI runs it) |

## License

[MIT](LICENSE)
