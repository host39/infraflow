# Headscale

[Headscale](https://headscale.net) is a coordination server for the official
Tailscale apps that you run yourself. It keeps the list of your machines and
introduces them to each other. Their traffic never passes through it: it goes
straight from one machine to the other, encrypted, or through a relay that
cannot read it.

`cloud-1`, a small rented server, runs it by default. **Nothing uses it until
you say so:** every machine joins hosted Tailscale unless
`tailscale_login_server` in `labs/common.yml` names another server. Run one or
the other; a machine is in one tailnet at a time. No public server? Set
`headscale: false` in `labs/cloud-1/lab.yml`, or delete cloud-1 from
`inventory.yml` and `main.yml`.

| | Hosted Tailscale | Headscale |
| --- | --- | --- |
| Who keeps the list of machines | Tailscale | You |
| Needs | An account | A public server, always on, that you keep up to date |
| When it is down | Rare | Connected machines keep talking; new ones cannot join |
| Admin console, sign-in with Google and others | Included | Command line; sign-in with your own OpenID provider |

## The One Public Service

Everything else in Infraflow answers only inside the tailnet. Headscale cannot:
machines must reach it before they are in one. So it gets a machine of its own,
and as little as possible on it:

- Port 443 is open to the internet, for Headscale alone. There is no nginx and
  no lego: Headscale gets its own certificate from Let's Encrypt over that same
  port. The DNS credentials for your domain never touch this machine.
- SSH is open to the internet too (`firewall_ssh_from_lan: true`), with keys
  only, a rate limit and penalties for failed logins. Leave it open while
  Headscale runs here. If Headscale breaks, the tailnet may go with it, and SSH
  over the tailnet would lock you out of the machine you need to repair. Your
  provider's web console is the last way in; try it once before you need it.
- The container runs as a user without rights, on a read-only file system.

## Start It

1. Rent a small server (1 CPU core and 1 GB of memory are enough) with Debian
   13 and your SSH key. Put its address in `inventory.yml`, in place of
   `203.0.113.10`.
2. Choose the names in `labs/cloud-1/lab.yml`. `headscale_domain` is public.
   `headscale_machine_domain` exists only inside the tailnet and must not
   contain the public name.
3. Add the public DNS record, before the deploy, because the certificate needs
   it:

   ```text
   headscale.example.com  A  203.0.113.10
   ```

   With Cloudflare choose **DNS only**.
4. Set the login server in `labs/common.yml`:

   ```yaml
   tailscale_login_server: https://headscale.example.com
   ```

5. Deploy cloud-1 first:

   ```sh
   make deploy LAB=cloud-1
   ```

   The first time it starts Headscale and then stops at the Tailscale step,
   because there is no key for your new tailnet yet.
6. On cloud-1, create a user and a key that all your servers can use for an
   hour:

   ```sh
   cd /srv/infraflow/headscale
   sudo docker compose exec app /ko-app/headscale users create john
   sudo docker compose exec app /ko-app/headscale preauthkeys create --user 1 --reusable --expiration 1h
   ```

7. Put the key in the secrets file as `tailscale_auth_key`. `make secrets` asks
   for it when there is none yet; to replace one, see [secrets](SECRETS.md).
8. Deploy cloud-1 again, then the others:

   ```sh
   make deploy LAB=cloud-1
   make deploy LAB=server-1
   ```

`sudo docker compose exec app /ko-app/headscale nodes list` shows who has
joined.

## Move From Hosted Tailscale

A machine that changes tailnets gets a new address, and a connection over the
old one breaks at that moment. So:

1. Make every server reachable without the tailnet: in `inventory.yml` set
   `ansible_host` to its LAN address again, set `firewall_ssh_from_lan: true` in
   its `lab.yml`, and run `make deploy LAB=server-1 TAGS=firewall`. Check that
   `ssh admin@<LAN address>` works.
2. Follow [Start It](#start-it). The Tailscale step sees that the login server
   changed and joins again. The rest of the same deploy moves every service to
   the new address.
3. Change the wildcard DNS record to the address the deploy prints at the end.
4. Join your phones and laptops: sign out in the Tailscale app, then on a
   computer run
   `tailscale up --login-server=https://headscale.example.com`; the phone apps
   have "Use an alternate server" in the menu of the accounts page. Headscale
   shows the command that approves the device.
5. Undo step 1, and remove the machines from the old tailnet.

To go back, set `tailscale_login_server: ""`, make a new key in the Tailscale
console, and do the same in the other direction.

## Who May Reach What

Without a policy, every machine in the tailnet may reach every other. To limit
that, write a [policy](https://headscale.net/stable/ref/acls/) like the
[example for hosted Tailscale](../examples/tailscale-policy.hujson), put it next
to `config.yaml.j2` and name it there under `policy.path`.

## Back It Up

`/srv/infraflow/headscale/data` holds the list of machines and the server's key.
Losing it means every machine must join again.
