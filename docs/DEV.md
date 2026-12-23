# Development

Working on Infraflow itself: the checks CI runs and how to run them locally.
`make setup` installs the pinned tools first.

## Checks

| Command | What it checks |
| --- | --- |
| `make lint` | yamllint, ansible-lint, shellcheck, zizmor, Compose files |
| `make leaks` | gitleaks over history and files, placeholder check |
| `make images` | Trivy scan of every pinned image |
| `make diagram-check` | The committed diagram matches `main.yml`, `inventory.yml`, `labs/` and `services/` |
| `make test` | Full deploy of main.yml's server-1 play on a throwaway machine with a test CA, twice, then `make plan` must find nothing to change (CI runs it). `ci/test.sh immich` picks the applications |

The diagram page is built by `ci/diagram/build.py` from the template
`ci/diagram/page.html`; run `make diagram` after changing `main.yml`, `inventory.yml`, a lab or a service
and commit `docs/diagram.html`. Before a push, run `make lint`, `make leaks`
and `make diagram-check`; `make test` needs Docker.
