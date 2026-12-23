# Development Guidance

Infraflow is a public example: use `example.com`, `192.0.2.0/24`, `203.0.113.0/24` and the names `server-1`, `cloud-1` and `laptop-1` only, never a real host, domain, address or person ([LEAK-PREVENTION.md](docs/LEAK-PREVENTION.md)). Secrets never enter the repository, not even encrypted ([SECRETS.md](docs/SECRETS.md)).

Start at `main.yml`: every machine's steps in order, each importing one file; every setting is in `labs/common.yml` or `labs/<machine>/lab.yml`, never in hidden defaults. Run `make lint`, `make leaks` and `make diagram-check` before considering work done; run `make diagram` after changing `main.yml`, `inventory.yml`, `labs/` or `services/` ([DEV.md](docs/DEV.md)). Markdown file names in `docs/` are capitals; headings use title case.

Before merging, follow [merging.md](.claude/rules/merging.md): from v1.0.0 on, a new vulnerability or one in an updated image stops the merge until the user has decided.
