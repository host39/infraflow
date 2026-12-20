# DNS Providers

The lab needs two things from your domain's public DNS:

| Record | What it is for | Who writes it |
| --- | --- | --- |
| `*.lab.example.com A 100.x.y.z` | Every lab name points at the server's tailnet address | You, once (the deploy prints the exact record) |
| `_acme-challenge.lab.example.com TXT` | Proves to Let's Encrypt that you own the domain, for the wildcard certificate | lego, automatically, for a few minutes at each renewal |

The wildcard record is public, but the address in it is a Tailscale address
(`100.64.0.0/10`): only devices on your tailnet can reach it, and the record
names no service. Public certificate logs show `*.lab.example.com` and
`lab.example.com`, never the names of your services.

## Which Provider?

| Provider | Price | Certificate renewal | Verdict |
| --- | --- | --- | --- |
| [Cloudflare](#cloudflare) | Free plan | Automatic (lego code `cloudflare`) | Recommended |
| [1984 Hosting FreeDNS](#1984-hosting-freedns) | Free | Automatic only with [challenge delegation](#delegate-only-the-challenge) | Fine with delegation |
| [FreeDNS at afraid.org](#freedns-at-afraidorg) | Free | Automatic only with [challenge delegation](#delegate-only-the-challenge) | Fine for your own domain; avoid shared subdomains |
| [Any other provider](#any-other-provider) | Varies | Automatic if lego supports its API | Check the list |

**Already paying for DNS at your registrar?** Move the domain's DNS to
Cloudflare's Free plan. You keep the domain where it is registered and only
change its nameservers. Cloudflare has the best-supported DNS API in lego and
most other ACME tools, scoped API tokens, and fast updates, so renewals just
work.

The server checks the certificate every day and renews it when it is due, so
a provider without an API that lego supports cannot renew on its own. Certificates are getting
shorter, which makes manual renewal worse every year:

| From | Let's Encrypt certificate lifetime | Validation reuse |
| --- | --- | --- |
| Today | 90 days | 30 days |
| 10 February 2027 | 64 days | 10 days |
| 16 February 2028 | 45 days | 7 hours |

Source: [Let's Encrypt, 64 day certs](https://letsencrypt.org/2026/10/07/64-day-certs).
With 45-day certificates, a manual setup needs you at the keyboard about
every month.

## Cloudflare

Automatic renewal, lego code `cloudflare`.

1. **Add the domain.** Sign up, **Add a domain**, enter `example.com`, pick
   the Free plan. Cloudflare copies the existing records; check them.
2. **Change the nameservers** at your registrar to the two Cloudflare shows.
   The domain stays registered where it is.
3. **Add the lab record** after the first deploy: **DNS > Records > Add
   record**, type `A`, name `*.lab`, IPv4 address the server's tailnet
   address, proxy status **DNS only** (grey cloud). Cloudflare cannot proxy
   to a tailnet address, and the lab must not go through it anyway.
4. **Create the API token:** **My Profile > API Tokens > Create Token >
   Create Custom Token**:

   | Setting | Value |
   | --- | --- |
   | Permissions | `Zone` / `DNS` / `Edit` and `Zone` / `Zone` / `Read` |
   | Zone Resources | `Include` / `Specific zone` / `example.com` |
   | Client IP Address Filtering | Optional: your public IP addresses |
   | TTL | Optional: an end date, if you rotate tokens on a schedule |

5. **Configure infraflow:** `lego_dns_provider: cloudflare` in
   `labs/common/settings.yml`,
   and give `make secrets` the value `CLOUDFLARE_DNS_API_TOKEN=<token>`.

The token can edit every record in `example.com`, not just the lab's. It
lives only on the server (`/srv/infraflow/lego/provider.env`, mode 0600) and
in the encrypted secrets file; rotate it if the server is lost. To limit it
further, use [challenge delegation](#delegate-only-the-challenge) to a second,
otherwise unused domain.

A note on subdomains: the lab's records are ordinary records inside the
`example.com` zone, which every Cloudflare plan allows, so `lab.example.com`
needs nothing special. What Cloudflare limits to the Enterprise plan is
[subdomain setup](https://developers.cloudflare.com/dns/zone-setups/subdomain-setup/),
where `lab.example.com` becomes a separate zone with its own nameservers.
infraflow does not need that.

## 1984 Hosting FreeDNS

1984 Hosting, an Icelandic company, runs a free DNS hosting service for
domains you own: register an account, add your domain, point the domain's
nameservers at 1984, and manage records in the web interface. Records can
have any name inside the domain, subdomains and wildcards included, so
`*.lab.example.com` works.

1984 FreeDNS has no API that lego supports. The acme.sh client has a plugin
for it that logs in to the 1984 website with your username, password and
TOTP secret; infraflow does not use it, because it depends on the website's
login form and holds the keys to your whole account. Use it like this
instead:

1. Add the lab record in the 1984 web interface:
   `*.lab.example.com A <server tailnet address>`.
2. Set up [challenge delegation](#delegate-only-the-challenge) for the
   certificate.

## FreeDNS at afraid.org

Not the same service as 1984 FreeDNS: the names are alike, but
[FreeDNS at afraid.org](https://freedns.afraid.org/) is a separate, US-based
service. It offers two things:

- **DNS hosting for your own domain**, like 1984. This works for infraflow
  the same way: add the wildcard record by hand and use
  [challenge delegation](#delegate-only-the-challenge).
- **Free subdomains of shared domains** that other people donated
  (`yourname.<shared domain>`). Avoid these for a lab: the domain's owner
  controls the zone and can take it back, and Let's Encrypt's rate limits are
  shared with every other user of that domain.

afraid.org has dynamic DNS update URLs for address records, but no TXT record
API that lego supports.

## Delegate Only the Challenge

Keep your domain's DNS where it is and hand only the certificate challenge to
a provider with an API. Let's Encrypt and lego follow a CNAME on the
challenge name.

1. Get a zone at an API provider: for example a second, otherwise unused
   domain on Cloudflare's Free plan, `example.net`. Nothing needs to exist in
   it yet; lego creates the record there.
2. At your current provider, add one record:
   `_acme-challenge.lab.example.com CNAME _acme-challenge.lab.example.net`.
3. Set `lego_dns_provider` and the credentials for the API provider, as in
   its own section.

Renewals then run unattended, and the API token can touch only the second
zone, never `example.com`.

## Manual Challenge (Try-Out Only)

lego can print the TXT record and wait while you add it by hand. Run it on
the server:

```sh
cd /srv/infraflow/lego
docker compose run --rm -e LEGO_DNS=manual lego run
```

Add the TXT record it prints at your provider, wait a minute, then press
Enter. The daily timer fails each time the certificate is due, until you
repeat this (see the lifetimes above).

## Any Other Provider

Find your provider's lego code and variables in the
[lego DNS provider list](https://go-acme.github.io/lego/dns/), or with:

```sh
docker run --rm goacme/lego dnshelp --code <code>
```

Give the token the narrowest permission the provider offers: DNS edits on
one zone.

## When Names Do Not Resolve

| Cause | Fix |
| --- | --- |
| The wildcard record is missing or points at an old address | Compare it with the address the deploy prints (`tailscale ip -4` on the server) |
| Your router's DNS rebind protection drops answers with private addresses (OpenWrt has it on by default) | Allow the lab domain on the router, on OpenWrt: `uci add_list dhcp.@dnsmasq[0].rebind_domain='lab.example.com' && uci commit dhcp && service dnsmasq restart`. Or, in the Tailscale console under **DNS**, add the nameserver `1.1.1.1` restricted to `lab.example.com` |
| No internet at home | Lab names come from public DNS, so they need the internet. The services keep running; you can reach them again once it is back |
