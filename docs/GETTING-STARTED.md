# Getting Started

This walks you from an empty server to Nextcloud over HTTPS on your tailnet.
It uses the example names: the server `server-1`, the laptop `laptop-1`, the
lab domain `lab.example.com`. Replace them with your own in your private
labs folder, never in this public repository.

## What You Need

| Thing | Notes |
| --- | --- |
| A server | Debian 13 (trixie), 2 CPU cores and 4 GB RAM or more, reachable over SSH from the laptop for the first run |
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

## 3. Describe Your Labs

`labs/` holds one folder per machine (`labs/server-1/lab.yml`,
`labs/laptop-1/lab.yml`) and the settings they share
(`labs/common/settings.yml`). Your real machines must not land in this public
repository, so copy the folder somewhere private and point infraflow at it:

```sh
mkdir -p ~/.config/infraflow/labs/common
cp labs/common/settings.yml ~/.config/infraflow/labs/common/
cp -r labs/server-1 labs/laptop-1 ~/.config/infraflow/labs/
export INFRAFLOW_LABS=~/.config/infraflow/labs   # add it to your shell profile
```

(With a private copy of the whole repository you can edit `labs/` in place
instead.) Then edit:

- `common/settings.yml`: your lab domain, your email for the certificate
  authority and your DNS provider's code.
- `server-1/lab.yml`: the server's LAN address and SSH user. Rename the
  folder to your server's name.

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

```sh
make deploy
```

The playbook, in order:

1. Sets the name, clock and language, installs common tools and turns on automatic security updates.
2. Hardens SSH (keys only, no root) and starts the nftables firewall.
3. Installs Tailscale and joins the tailnet as `server-1`.
4. Installs Docker Engine and Compose.
5. Gets the wildcard certificate for `*.lab.example.com` with lego and installs a daily renewal timer.
6. Starts nginx on the tailnet address, with one site per application.
7. Starts Nextcloud with PostgreSQL and Valkey and waits until it is installed.
8. Prints the public DNS record the lab needs.

It asks for the sudo password first (`ASK_SUDO=0` skips the question where
sudo needs none). The same run sets up `laptop-1`, the deployer itself, when
it runs Debian 13: KDE Plasma, common apps, SSH entries for the servers and
Tailscale ([machine setup](MACHINE-SETUP.md)). On another system, or to
build only the server, run `make deploy LAB=server-1`.

The first run takes about 10 minutes, mostly the Nextcloud install. Running
it again changes only what drifted.

## 6. Add the Lab's DNS Record

At your DNS provider, add the record the deploy printed at the end:

```text
*.lab.example.com  A  <server tailnet address>
```

`tailscale ip -4` on the server shows the address. It is a tailnet address,
so the record is useless to anyone outside your tailnet. Provider steps are
in [DNS providers](DNS-PROVIDERS.md).

## 7. Open Nextcloud

Open `https://cloud.lab.example.com` on the laptop and sign in as `admin`.
The password is in the secrets file:

```sh
SOPS_AGE_KEY_FILE=~/.config/infraflow/age.key sops decrypt --extract '["nextcloud_admin_password"]' ~/.config/infraflow/secrets.sops.yaml
```

## 8. Close SSH to the LAN

Now that the server is on the tailnet, edit its `lab.yml`: set
`host: server-1` under `connection:` and `firewall_ssh_from: tailnet`
under `settings:`, then run
`make deploy` again. From now on SSH answers only over Tailscale.

## When Something Fails

| Symptom | Check |
| --- | --- |
| The certificate step fails | The DNS token's permissions and the provider code; `docker compose run --rm lego run` in `/srv/infraflow/lego` shows lego's own output |
| The name does not resolve | The wildcard record; `dig +short cloud.lab.example.com` must print the server's tailnet address. See [when names do not resolve](DNS-PROVIDERS.md#when-names-do-not-resolve) |
| Nextcloud is not healthy | `docker compose logs app` in `/srv/infraflow/nextcloud` |
