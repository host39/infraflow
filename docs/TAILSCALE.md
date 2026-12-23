# Tailscale

Hosted Tailscale is the lab's private network. You can run the server behind it
yourself instead ([Headscale](HEADSCALE.md)). Servers listen only on their
tailnet address, and the firewall drops anything for that address that
arrives from the LAN.

## One-Time Setup in the Admin Console

1. **Access controls:** add the tag and rules from
   [`examples/tailscale-policy.hujson`](../examples/tailscale-policy.hujson):
   `tag:server` owned by admins, tailnet members may reach servers on HTTP,
   HTTPS and the ports of Samba, Syncthing and Gitea, only admins on SSH.
2. **Keys > Generate auth key:** one-off (not reusable), pre-approved, tag
   `tag:server`. Give it to `make secrets`. Tagged machines do not expire, and
   a one-off key is useless once used.

## Clients

Install the official Tailscale app on each laptop or phone and sign in. The
lab's public wildcard record points at the server's tailnet address
([DNS providers](DNS-PROVIDERS.md)), so `https://cloud.lab.example.com` works
from any of them and from nowhere else.

## SSH

The first deploy reaches the server over the LAN. Afterwards set
`ansible_host: <server name>` in `inventory.yml` and
`firewall_ssh_from_lan: false` in the server's `lab.yml`, so SSH answers only on the tailnet.
