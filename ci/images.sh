#!/usr/bin/env bash
# Scans every pinned image for known vulnerabilities that already have a fix.
# Critical findings fail the run; high ones are reported for review.
set -euo pipefail
cd "$(dirname "$0")/.."

mapfile -t images < <(grep -rhoE '^\s*image:\s*\S+@sha256:[0-9a-f]{64}' roles services ci \
  | sed -E 's/^\s*image:\s*//' | sort -u)
status=0
for image in "${images[@]}"; do
  echo "== $image"
  trivy image --quiet --ignore-unfixed --scanners vuln --severity HIGH "$image" || true
  trivy image --quiet --ignore-unfixed --scanners vuln --severity CRITICAL --exit-code 1 --ignorefile .trivyignore.yaml "$image" || status=1
done
exit "$status"
