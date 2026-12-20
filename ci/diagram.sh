#!/usr/bin/env bash
# Renders docs/infrastructure.svg from an inventory (default: the example).
# With --check, fails when the committed SVG is not what the config renders.
set -euo pipefail
cd "$(dirname "$0")/.."

check=false
if [[ "${1:-}" == "--check" ]]; then check=true; shift; fi
inventory="${1:-examples/inventory.example.yml}"
out="${2:-docs/infrastructure.svg}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

python3 ci/diagram.py "$inventory" >"$tmp/infrastructure.d2"
d2 "$tmp/infrastructure.d2" "$tmp/infrastructure.svg" >/dev/null

if $check; then
  if ! cmp -s "$tmp/infrastructure.svg" "$out"; then
    echo "$out is stale: run make diagram and commit it." >&2
    exit 1
  fi
  echo "Diagram is up to date"
else
  cp "$tmp/infrastructure.svg" "$out"
  echo "Wrote $out"
fi
