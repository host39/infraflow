# Applications Behind a VPN

An application can send its internet traffic through a VPN provider while you
still reach it as always, through nginx on your tailnet. Jellyfin is the
example: its internet traffic leaves through the VPN.

This has nothing to do with [Tailscale](TAILSCALE.md), which connects your own
machines. The VPN here is a commercial provider or a server of your own that
speaks WireGuard.

## How It Works

[`services/applications/jellyfin/compose.yaml`](../services/applications/jellyfin/compose.yaml)
has two containers:

| Container | Does |
| --- | --- |
| `vpn` | The WireGuard client ([Gluetun](https://github.com/qdm12/gluetun)). It has the network, the tunnel and a firewall |
| `app` | Jellyfin, with `network_mode: service:vpn`: it has no network of its own and uses the one of `vpn` |

- **Kill switch:** the firewall in `vpn` drops everything that would leave
  outside the tunnel. When the VPN is down, Jellyfin has no internet; it never
  falls back to your own connection.
- **The way in:** the firewall accepts only Jellyfin's port, and nginx reaches
  it over the edge network, so the site keeps working while the VPN is down.
- **DNS** goes through the tunnel too.

The `vpn` container needs `NET_ADMIN`, which the other containers do not get.
It applies to that container's own network, not the server's.

## Set It Up

1. Download a WireGuard configuration file (`.conf`) from your provider. The
   `Endpoint` in it must be an IP address, not a name.
2. Run `make secrets` and give it the path. It keeps the file's content with
   the other secrets, never in the repository.
3. Run `make deploy LAB=server-1 TAGS=jellyfin`.

No VPN? Set `jellyfin: false` in `lab.yml`, or remove the VPN from it: delete
the `vpn` service, `network_mode` and `depends_on`, and give `app` the `edge`
network with the alias `jellyfin`.

## Check It

On the server, in `/srv/infraflow/jellyfin`:

```sh
docker compose exec app curl -s https://www.cloudflare.com/cdn-cgi/trace | grep ip=
docker compose stop vpn   # stops the tunnel; Jellyfin stops with it
```

The first prints the VPN's address, not yours.

## Put Another Application Behind It

Give each application its own `vpn` container; most providers want a separate
configuration file per connection anyway.

1. Copy the `vpn` service and the `vpn_config` secret from Jellyfin's
   `compose.yaml` into the application's. Set `FIREWALL_INPUT_PORTS` to the
   application's port and the alias to its name.
2. In the application's service, replace `networks` with
   `network_mode: service:vpn` and add `depends_on` as Jellyfin has it.
3. Copy `provided: vpn_config` into its `service.yml`.

Containers behind the same `vpn` container reach each other at `localhost`. A
database stays on the application's own internal network: add that network to
the `vpn` service, so the application can reach it, and add its subnet to
`FIREWALL_OUTBOUND_SUBNETS`.
