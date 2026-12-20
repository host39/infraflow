# Development Guidance

Infraflow is a public example: use `example.com`, `192.0.2.0/24` and the names `server-1` and `laptop-1` only, never a real host, domain, address or person ([LEAK-PREVENTION.md](docs/LEAK-PREVENTION.md)). Secrets never enter the repository, not even encrypted ([SECRETS.md](docs/SECRETS.md)).

Run `make lint`, `make leaks` and `make diagram-check` before considering work done; run `make diagram` after changing `labs/` or `services/` ([DEV.md](docs/DEV.md)). Markdown file names in `docs/` are capitals; headings use title case.
