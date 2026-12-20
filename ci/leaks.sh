#!/usr/bin/env bash
# Secret and leak checks: gitleaks over the full history and the working
# tree, then the placeholder check (ci/placeholders.py). Runs in pre-commit
# and CI; run it by hand before every push.
set -euo pipefail
cd "$(dirname "$0")/.."

gitleaks git --redact --no-banner .
gitleaks dir --redact --no-banner .
python3 ci/placeholders.py
