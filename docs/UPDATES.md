# Updates

Everything that runs is pinned: images by tag and digest, GitHub Actions by
commit, Python tools by version, downloaded tools by version and checksum.
Nothing updates itself.

## How an Update Arrives

1. Dependabot opens a pull request for an image, action or Python tool as soon
   as it finds the release.
2. CI runs every check, including the full throwaway deploy.
3. A person reads the release notes and merges.
4. The deployer pulls `main` and runs `make deploy`. Only the changed
   services restart.

Major versions of Nextcloud and of the databases are never proposed: they need
a planned migration. Dependabot cannot follow Ente either, whose images are named
after commits: look for newer ones at
[ghcr.io/ente](https://github.com/orgs/ente/packages) once a month, and change server and web together.

## Release Wait

Before v1.0.0, new versions do not wait. The change that releases v1.0.0 turns
a wait of four days on, so a broken or compromised release is likely pulled
before it gets here:

- `default-days: 4` in place of every `0` in `.github/dependabot.yml`
- `WATCHTOWER_COOLDOWN_DELAY: 4d` in
  `services/applications/watchtower/compose.yaml`
- The same age for what is updated by hand: Ente and `ci/tools.sh`

Security updates skip the wait. Keep the zeros until then, because Dependabot
waits three days without a setting.

## Security Fixes

When an advisory affects a pinned version, update it first:
confirm the advisory and the fixed version, change the pin, let CI pass,
merge and deploy. The base system takes Debian security updates every day on
its own (unattended-upgrades).

## Vulnerability Scan

`make images` runs Trivy on every pinned image, and so does each pull request.
It lists the critical vulnerabilities that already have a fix, in the check's
summary and in `.cache/vulnerabilities.md`. Many popular images ship with some,
mostly in system libraries, and only their makers can fix them. Read the list
before you switch an application on.

The check fails only for the images everything depends on (nginx, lego,
PostgreSQL, Valkey) and for Headscale, which the internet reaches. A finding
there that has been judged harmless goes in `.trivyignore.yaml` with the reason
and an expiry date, so it is looked at again.

From v1.0.0 on, a new vulnerability, or any in an image that a pull request adds
or updates, also stops the merge until the owner has decided
([the rule](../.claude/rules/merging.md)).

## Tools Outside Dependabot

`ci/tools.sh` pins sops, age, gitleaks and Trivy with checksums. Review
them monthly: pick a release, update the version and the
SHA-256 together.
