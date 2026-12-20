#!/usr/bin/env bash
# Builds docs/diagram.html, the interactive diagram, from a labs folder
# (default: labs/). With --check, fails when the committed page is not what
# the configuration builds.
set -euo pipefail
cd "$(dirname "$0")/.."

check=false
if [[ "${1:-}" == "--check" ]]; then check=true; shift; fi
labs="${1:-labs}"
out="${2:-docs/diagram.html}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

python3 ci/diagram/build.py "$labs" >"$tmp/diagram.html"

if $check; then
  if ! cmp -s "$tmp/diagram.html" "$out"; then
    echo "$out is stale: run make diagram and commit it." >&2
    exit 1
  fi
  echo "Diagram is up to date"
else
  cp "$tmp/diagram.html" "$out"
  echo "Wrote $out"
fi
