#!/usr/bin/env bash
# Static checks: YAML, Ansible, shell, workflows, compose files and nginx.
set -euo pipefail
cd "$(dirname "$0")/.."

yamllint -s .
ansible-lint --offline -q
shellcheck ci/*.sh ci/acme-test/*.sh
zizmor --offline --min-severity low .github/workflows

# The compose templates must stay valid Compose once rendered. Placeholders
# get dummy values; only the structure is checked here.
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
touch "$tmp/provider.env"
for file in services/applications/*/compose.yaml services/platform/*/templates/compose.yaml ci/acme-test/compose.yaml; do
  python3 - "$file" >"$tmp/compose.yaml" <<'PY'
import re, sys
text = open(sys.argv[1]).read()
text = re.sub(r"\{\{.*?\}\}(?=/)", "/srv", text)
print(re.sub(r"\{\{.*?\}\}", "127.0.0.1", text))
PY
  docker compose -f "$tmp/compose.yaml" config --quiet
  echo "compose ok: $file"
done
