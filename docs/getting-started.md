# Getting Started

This walks you from an empty server to Nextcloud over HTTPS on your tailnet.
It uses the example names: the server `server-1`, the laptop `laptop-1`, the
lab domain `lab.example.com`. Replace them with your own in your private
inventory, never in this repository.

## What You Need

| Thing | Notes |
| --- | --- |
| A server | Debian 13 (trixie), 2 CPU cores and 4 GB RAM or more, reachable over SSH from the laptop for the first run |
| A laptop | Linux or macOS with Python 3.12+, git and make. It is the deployer: it holds the secrets and runs Ansible |
| A Tailscale account | The free plan is enough ([tailscale](tailscale.md)) |
| A domain | Any domain whose DNS you can edit, with a provider lego supports for automatic renewal ([DNS providers](dns-providers.md)) |

## 1. Prepare the Server

Install Debian 13 with an SSH server and a sudo user (`admin` in the
example). Copy the laptop's SSH key to it:

```sh
ssh-copy-id admin@192.0.2.10
```

## 2. Prepare the Laptop

```sh
git clone https://github.com/host39/infraflow.git
cd infraflow
make setup
```

Install the Tailscale client on the laptop and sign in.

## 3. Write Your Private Inventory

```sh
mkdir -p ~/.config/infraflow
cp examples/inventory.example.yml ~/.config/infraflow/inventory.yml
```

Edit the copy: your lab domain, the server's LAN address and SSH user, your
email for the certificate authority and your DNS provider's code. The copy
stays in `~/.config/infraflow`; the playbook refuses an inventory inside the
repository.

## 4. Create the Secrets

1. In the Tailscale admin console, create an auth key: one-off,
   pre-approved, with the tag `tag:server` ([tailscale](tailscale.md)).
2. Create a DNS API token for your provider ([DNS providers](dns-providers.md)).
3. Run:

```sh
make secrets
```

It asks for the auth key and the token, generates the service passwords and
writes everything encrypted to `~/.config/infraflow/secrets.sops.yaml`. The
age key that opens it is `~/.config/infraflow/age.key`: back it up somewhere
safe, offline.

## 5. Deploy

```sh
make deploy
```

The playbook, in order:

1. Installs base packages, automatic security updates and the nftables firewall.
2. Installs Tailscale and joins the tailnet as `server-1`.
3. Installs Docker Engine and Compose.
4. Starts CoreDNS with a record for every enabled service.
5. Gets the wildcard certificate for `*.lab.example.com` and installs a daily renewal timer.
6. Starts nginx on the tailnet address.
7. Starts Nextcloud with PostgreSQL and Valkey and waits until it is installed.

The first run takes about 10 minutes, mostly the Nextcloud install. Running
it again changes only what drifted.

## 6. Point the Tailnet at the Lab DNS

In the Tailscale admin console, open **DNS**, add a nameserver, enter the
server's tailnet address (`tailscale ip -4` on the server) and turn on
**Restrict to domain** with `lab.example.com`. Every device on the tailnet now
resolves lab names through the server, and everything else as before.

## 7. Open Nextcloud

Open `https://cloud.lab.example.com` on the laptop and sign in as `admin`.
The password is in the secrets file:

```sh
SOPS_AGE_KEY_FILE=~/.config/infraflow/age.key sops decrypt --extract '["nextcloud_admin_password"]' ~/.config/infraflow/secrets.sops.yaml
```

## 8. Close SSH to the LAN

Now that the server is on the tailnet, edit your inventory: set
`ansible_host: server-1` and `base_firewall_ssh_from: tailnet`, then run
`make deploy` again. From now on SSH answers only over Tailscale.

## When Something Fails

| Symptom | Check |
| --- | --- |
| The certificate step fails | The DNS token's permissions and the provider code; `docker compose run --rm lego run` in `/srv/infraflow/certs` shows lego's own output |
| The name does not resolve | Split DNS in the Tailscale console; `dig @<server tailnet address> cloud.lab.example.com` |
| Nextcloud is not healthy | `docker compose logs app` in `/srv/infraflow/nextcloud` |
