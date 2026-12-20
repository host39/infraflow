# Development

Working on Infraflow itself: the checks CI runs and how to run them locally.
`make setup` installs the pinned tools first.

## Checks

| Command | What it checks |
| --- | --- |
| `make lint` | yamllint, ansible-lint, shellcheck, zizmor, Compose files |
| `make leaks` | gitleaks over history and files, placeholder check |
| `make images` | Trivy scan of every pinned image |
| `make diagram-check` | The committed diagram matches `labs/` and `services/` |
| `make test` | Full deploy on a throwaway machine with a test CA (CI runs it) |

The diagram page is built by `ci/diagram/build.py` from the template
`ci/diagram/page.html`; run `make diagram` after changing a lab or a service
and commit `docs/diagram.html`. Before a push, run `make lint`, `make leaks`
and `make diagram-check`; `make test` needs Docker.
