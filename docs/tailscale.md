# Tailscale

Hosted Tailscale is the lab's private network. Servers listen only on their
tailnet address, and the firewall drops anything for that address that
arrives from the LAN.

## One-Time Setup in the Admin Console

1. **Access controls:** add the tag and rules from
   [`examples/tailscale-policy.hujson`](../examples/tailscale-policy.hujson):
   `tag:server` owned by admins, tailnet members may reach servers on DNS and
   HTTPS, only admins on SSH.
2. **Keys > Generate auth key:** one-off (not reusable), pre-approved, tag
   `tag:server`. Give it to `make secrets`. Tagged machines do not expire, and
   a one-off key is useless once used.
3. **DNS** (after the first deploy): add the server's tailnet address as a
   nameserver, restricted to your lab domain. This is split DNS: only lab
   names go to the server.

## Clients

Install the official Tailscale app on each laptop or phone and sign in. With
split DNS set, `https://cloud.lab.example.com` works from any of them.

## SSH

The first deploy reaches the server over the LAN. Afterwards set
`ansible_host: <server name>` and `base_firewall_ssh_from: tailnet` in the
inventory, so SSH answers only on the tailnet.
