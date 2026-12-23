# Getting Started

This walks you from an empty server to your applications over HTTPS on your
tailnet. It uses the example names: the server `server-1`, the laptop
`laptop-1`, the lab domain `lab.example.com`. Replace them with your own in your private
labs folder, never in this public repository.

## What You Need

| Thing | Notes |
| --- | --- |
| A server | Debian 13 (trixie), 4 CPU cores and 16 GB RAM for the applications that are on by default ([less is enough](#choose-your-applications) with fewer), reachable over SSH from the laptop for the first run |
| A laptop | Linux or macOS with Python 3.13+, git and make. It is the deployer: it holds the secrets and runs Ansible |
| A Tailscale account | The free plan is enough ([tailscale](TAILSCALE.md)) |
| A domain | Any domain whose DNS you can edit, with a provider lego supports for automatic renewal ([DNS providers](DNS-PROVIDERS.md)) |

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

## 3. Describe Your Lab

Your real machines must not land in this public repository, so make a
private copy first: create an empty private repository, then

```sh
git remote rename origin upstream
git remote add origin <your private repository>
git push -u origin main
```

Pull later improvements with `git pull upstream main`. Then edit, in this
order (each file says what it holds):

- `inventory.yml`: your machines and how to reach them. Rename `server-1`
  to your server's name and set its LAN address and SSH user.
- `labs/common.yml`: your lab domain, your email for the certificate
  authority and your DNS provider's code.
- `labs/<machine>/lab.yml`: every setting of each machine. Rename the folders
  to match `inventory.yml`.
- `main.yml`: the machine names in `hosts:` and `vars_files:`.

The third example machine, `cloud-1`, is a small public server for
[Headscale](HEADSCALE.md). You do not need it with a Tailscale account: delete
it from `inventory.yml` and `main.yml`.

### Choose Your Applications

`applications` in the server's `lab.yml` has one switch per application. Set
the ones you do not want to `false` before the first deploy: they get no
secrets, no site and no containers. You can switch any of them later; its data
stays when you turn it off.

All of them together need about 9 GB of memory while nobody uses them, and more
when they work, so plan for 16 GB. With less, switch off the largest first. This
is what each used in a test, just started and empty, with its database:

| Application | Memory |
| --- | --- |
| Metabase | 1.7 GB |
| Immich, Euro-Office | 1.3 GB each |
| Paperless-ngx | 0.8 GB |
| Linkwarden, SparkyFitness | 0.5 GB each |
| Joplin Server | 0.4 GB |
| Home Assistant, PeerTube, Jellyfin with its VPN | 0.3 GB each |
| The other fourteen together | 1.1 GB |

Jellyfin goes through a VPN and needs your provider's file first
([VPN](VPN.md)); switch it off if you have none. The deploy stops at once, before
it changes anything, when something like this is missing.

## 4. Create the Secrets

1. In the Tailscale admin console, create an auth key: one-off,
   pre-approved, with the tag `tag:server` ([tailscale](TAILSCALE.md)).
2. Create a DNS API token for your provider ([DNS providers](DNS-PROVIDERS.md)).
3. Run:

```sh
make secrets
```

It asks for the auth key and the token, generates the service passwords and
writes everything encrypted to `~/.config/infraflow/secrets.sops.yaml`. The
age key that opens it is `~/.config/infraflow/age.key`: back it up somewhere
safe, offline.

## 5. Deploy

First see what would happen, without changing anything:

```sh
make steps                 # every step and task, in order, for every machine
make plan LAB=server-1     # what would change on server-1, as a diff
```

Then run it:

```sh
make deploy LAB=server-1
```

Exactly what happens is [`main.yml`](../main.yml), read top to bottom: for
`server-1` it loads the secrets, then sets up the system, SSH, the firewall,
Tailscale and Docker, gets the wildcard certificate with lego, starts nginx
and then each application, one after another, and prints the public DNS record the lab needs. Each step
names the file that does it, and each file starts with a list of what it does.

It asks for the sudo password first (`ASK_SUDO=0` skips the question where
sudo needs none). `make deploy` without `LAB` also sets up `laptop-1`, the
deployer itself, when it runs Debian 13 ([machine setup](MACHINE-SETUP.md)).
`TAGS=firewall` runs one step only.

The first run takes about 10 minutes for Nextcloud alone and much longer with
everything on, mostly image downloads and first installs. Running it again changes only what drifted, and `make plan` shows that drift first.

## 6. Add the Lab's DNS Record

At your DNS provider, add the record the deploy printed at the end:

```text
*.lab.example.com  A  <server tailnet address>
```

`tailscale ip -4` on the server shows the address. It is a tailnet address,
so the record is useless to anyone outside your tailnet. Provider steps are
in [DNS providers](DNS-PROVIDERS.md).

## 7. Open the Applications

Open `https://cloud.lab.example.com`, Nextcloud, on the laptop and sign in as
`admin`. The password is in the secrets file:

```sh
SOPS_AGE_KEY_FILE=~/.config/infraflow/age.key sops decrypt --extract '["nextcloud_admin_password"]' ~/.config/infraflow/secrets.sops.yaml
```

The [list of applications](ARCHITECTURE.md#applications) has the other
addresses. Some let the first visitor create the account: open those right
away. Then stop new sign-ups with the `_registration` settings in the server's
`lab.yml`.

## 8. Close SSH to the LAN

Now that the server is on the tailnet, set `ansible_host: server-1` in
`inventory.yml` and `firewall_ssh_from_lan: false` in its `lab.yml`, then run
`make plan LAB=server-1` and `make deploy LAB=server-1` again. From now on SSH answers only over Tailscale.

## When Something Fails

| Symptom | Check |
| --- | --- |
| The certificate step fails | The DNS token's permissions and the provider code; `docker compose run --rm lego run` in `/srv/infraflow/lego` shows lego's own output |
| The name does not resolve | The wildcard record; `dig +short cloud.lab.example.com` must print the server's tailnet address. See [when names do not resolve](DNS-PROVIDERS.md#when-names-do-not-resolve) |
| Nextcloud is not healthy | `docker compose logs app` in `/srv/infraflow/nextcloud` |
