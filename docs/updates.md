# Updates

Everything that runs is pinned: images by tag and digest, GitHub Actions by
commit, Python tools by version, downloaded tools by version and checksum.
Nothing updates itself.

## How an Update Arrives

1. Dependabot opens a pull request for an image, action or Python tool once
   the release is **7 days old**. Security updates skip the wait.
2. CI runs every check, including the full throwaway deploy.
3. A person reads the release notes and merges.
4. The deployer pulls `main` and runs `make deploy`. Only the changed
   services restart.

Major versions of Nextcloud and PostgreSQL are never proposed: they need a
planned migration.

## Security Fixes

When an advisory affects a pinned version, update it without waiting:
confirm the advisory and the fixed version, change the pin, let CI pass,
merge and deploy. The base system takes Debian security updates every day on
its own (unattended-upgrades).

## Vulnerability Scan

`make images` runs Trivy on every pinned image. A critical finding with a
fix fails CI; high findings are listed for review. A finding that cannot be
fixed yet and has been judged harmless goes in `.trivyignore.yaml` with the
reason and an expiry date, so it is looked at again.

## Tools Outside Dependabot

`ci/tools.sh` pins d2, sops, age, gitleaks and Trivy with checksums. Review
them monthly: pick a release at least 7 days old, update the version and the
SHA-256 together.
