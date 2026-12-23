# Secrets

Secrets never enter this repository, not even encrypted, and GitHub never
sees them. They live on the deployer (the laptop that runs `make deploy`).

## Where They Are

| File | What it holds |
| --- | --- |
| `~/.config/infraflow/secrets.sops.yaml` | The secrets, encrypted with SOPS to an age key |
| `~/.config/infraflow/age.key` | The age identity that opens them, mode 0600 |

Set `INFRAFLOW_HOME` to use another folder. It must be outside the
repository; the scripts and the playbook refuse paths inside it.

## What Is Secret

| Name | Made by | Reaches the server as |
| --- | --- | --- |
| `tailscale_auth_key` | You, in the Tailscale console | A file in `/run` (memory), deleted right after joining |
| `dns_provider_env` | You, at your DNS provider | `/srv/infraflow/lego/provider.env`, mode 0600, read only by lego |
| `<app>_<name>` | `make secrets`, 32 random bytes | `/srv/infraflow/<app>/secrets/<name>`, a 0700 folder, mounted into the containers that need it |
| `<app>_<name>` listed under `provided:` | You: a file such as a VPN configuration; `make secrets` asks for its path and keeps a copy | The same |

Ansible tasks that handle secret values run with `no_log`, so values do not
appear in its output.

## Day-to-Day

- `make secrets` adds what is missing for the applications that are on in
  `labs/`, and never changes values that exist.
- To read one value: `sops decrypt --extract '["nextcloud_admin_password"]' ~/.config/infraflow/secrets.sops.yaml`
  (with `SOPS_AGE_KEY_FILE=~/.config/infraflow/age.key`).
- To change one: `sops edit ~/.config/infraflow/secrets.sops.yaml`, then
  `make deploy`. Services whose secret files change are recreated.

## Back Up the Key

Losing `age.key` means losing access to every secret in the file. Keep a copy
offline, away from the laptop. A later step replaces the plain key file with
hardware keys.
