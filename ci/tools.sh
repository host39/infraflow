#!/usr/bin/env bash
# Installs the pinned command line tools CI and `make` use into $TOOLS_DIR
# (default .cache/bin), checking each download against its SHA-256.
set -euo pipefail

dir="${TOOLS_DIR:-$(cd "$(dirname "$0")/.." && pwd)/.cache/bin}"
mkdir -p "$dir"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

fetch() { # name url sha256
  curl -fsSL -o "$tmp/$1" "$2"
  echo "$3  $tmp/$1" | sha256sum -c --quiet -
}

fetch d2.tgz https://github.com/terrastruct/d2/releases/download/v0.11.0/d2-v0.11.0-linux-amd64.tar.gz \
  ea30b3d25ff70632f54f57d53970c8e782d50ae5448f3328897feea1fc280460
tar -xzf "$tmp/d2.tgz" -C "$tmp" && install -m 0755 "$tmp/d2-v0.11.0/bin/d2" "$dir/d2"

fetch sops https://github.com/getsops/sops/releases/download/v3.13.3/sops-v3.13.3.linux.amd64 \
  e5bec3346a873ae91d871550f3e698c1aad962aff462a080e40f25fde17fef6b
install -m 0755 "$tmp/sops" "$dir/sops"

fetch age.tgz https://github.com/FiloSottile/age/releases/download/v1.4.0/age-v1.4.0-linux-amd64.tar.gz \
  63d2f666efd5456eff86c956449ecb322f2b6eb6c5a5af4714ebb318650867cd
tar -xzf "$tmp/age.tgz" -C "$tmp" && install -m 0755 "$tmp/age/age" "$tmp/age/age-keygen" "$dir/"

fetch gitleaks.tgz https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz \
  551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
tar -xzf "$tmp/gitleaks.tgz" -C "$tmp" gitleaks && install -m 0755 "$tmp/gitleaks" "$dir/gitleaks"

fetch trivy.tgz https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz \
  c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6
tar -xzf "$tmp/trivy.tgz" -C "$tmp" trivy && install -m 0755 "$tmp/trivy" "$dir/trivy"

echo "Tools installed in $dir"
