# DNS Providers

The lab gets one wildcard certificate, `*.lab.example.com`, from Let's
Encrypt by the DNS-01 challenge. The certificate step needs to create one
short-lived TXT record, `_acme-challenge.lab.example.com`, in your domain's
public DNS. Nothing else about the lab is ever published: the lab's names
live only in the lab's own DNS.

The server renews by itself every day, so the provider needs an API that
[lego](https://go-acme.github.io/lego/dns/) supports. Set the provider in the
inventory and its credentials in the secrets file:

| Inventory | Secrets file |
| --- | --- |
| `certs_dns_provider: <lego code>` | `dns_provider_env: {NAME: value}` |

Public certificate logs will show `*.lab.example.com` and `lab.example.com`,
never the names of your services.

## Cloudflare

Automatic: lego code `cloudflare`.

1. Add your domain (`example.com`) to Cloudflare. The Free plan is enough.
2. Create an API token: **My Profile > API Tokens > Create Token**, template
   **Edit zone DNS**, **Zone Resources**: include only `example.com`.
3. Set `certs_dns_provider: cloudflare` and give `make secrets`:
   `CLOUDFLARE_DNS_API_TOKEN=<token>`.

A note on subdomains: the challenge record is an ordinary record inside the
`example.com` zone, which every Cloudflare plan allows. What Cloudflare limits
to the Enterprise plan is
[subdomain setup](https://developers.cloudflare.com/dns/zone-setups/subdomain-setup/),
where `lab.example.com` becomes a separate zone with its own nameservers.
infraflow does not need that. The catch is scope: the token can edit every
record in `example.com`, not just the lab's challenge record, so keep it on
the server only and rotate it if the server is lost.

## 1984 Hosting FreeDNS

1984 FreeDNS hosts the zone for free and manages records for any name in it,
subdomains included, through its web interface. It has no API for TXT
records that lego supports, so the challenge record cannot be created
automatically. Two ways to use it:

### Delegate Only the Challenge (Recommended)

Keep `example.com` at 1984 FreeDNS and hand only the challenge name to a
provider with an API. lego follows the CNAME.

1. In a zone at an API provider (for example a second, otherwise unused
   domain on Cloudflare's Free plan, `example.net`), nothing needs to exist
   yet; lego creates the record there.
2. At 1984 FreeDNS, add one record:
   `_acme-challenge.lab.example.com. CNAME _acme-challenge.lab.example.net.`
3. Set `certs_dns_provider` and the credentials for the API provider, as in
   its own section.

Renewals then run unattended, and the API token can only touch the second
zone, not `example.com`.

### Manual Challenge (Try-Out Only)

lego can print the TXT record and wait while you add it by hand. Certificates
expire after 90 days or less, so this needs you at every renewal and does not
suit a lab that should run on its own. Run it on the server:

```sh
cd /srv/infraflow/certs
docker compose run --rm -e LEGO_DNS=manual lego run
```

Add the TXT record it prints at 1984 FreeDNS, wait a minute, then press
Enter. The daily timer will fail until the certificate is due again.

## Any Other Provider

Find your provider's code and variables with:

```sh
docker run --rm goacme/lego dnshelp --code <code>
```

Give the token the narrowest permission the provider offers: DNS edits on
one zone.
