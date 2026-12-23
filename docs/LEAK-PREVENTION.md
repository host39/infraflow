# Leak Prevention

This repository is public. It must never show anything about a real lab: no
secrets, hostnames, domains, tailnet names, IP addresses, usernames or lists
of the services someone runs. The `labs/` folder here holds only the
example machines; your own machines live in a private copy of this repository (see
[getting started](GETTING-STARTED.md)).

## Placeholders to Use

| Kind | Use |
| --- | --- |
| Machines | `server-1`, `cloud-1`, `laptop-1` |
| People | `admin`, John Doe (`john`), Jane Doe (`jane`) |
| Domains | `example.com`, `lab.example.com`, `example.net` |
| Tailnet | `<tailnet>.ts.net` |
| IP addresses | `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` |
| Email | `admin@example.com` |

## Automatic Checks

`ci/leaks.sh` runs in pre-commit and in CI:

- gitleaks over the full git history and the working tree.
- `ci/placeholders.py`: fails on tailnet names, IP addresses outside the
  ranges above, and email addresses or domains outside an allowlist of
  public projects. It scans the generated diagram too.
- Your personal denylist: put real names, domains and host codes, one per
  line, in a file outside the repository and point `INFRAFLOW_DENYLIST` at
  it. The pre-commit hook then fails on any of them, and the list itself never
  enters git.

## Before Every Push

- [ ] `make leaks` passes with your denylist set.
- [ ] `git diff --cached` shows only placeholders.
- [ ] Commits use your GitHub noreply email.
- [ ] Screenshots come from a throwaway install with placeholder names.
- [ ] No real lab, secrets file or age key was copied into the repository
      (`.gitignore` blocks the usual names, but check).

## If Something Leaks

Treat any pushed secret as known: revoke or rotate it first, then remove it
from the history. Removing it alone is not enough, because clones and
caches keep it.
