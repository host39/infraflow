#!/usr/bin/env python3
"""Create or complete the encrypted secrets file on the deployer.

Everything lives in INFRAFLOW_HOME (default ~/.config/infraflow), outside the
repository:

  age.key             the age identity that opens the secrets (mode 0600)
  secrets.sops.yaml   the secrets, encrypted with SOPS to that identity

Missing service passwords are generated. The Tailscale auth key and the DNS
provider credentials are asked for (or read from TAILSCALE_AUTH_KEY and
DNS_PROVIDER_ENV="NAME=value,NAME2=value2"). Plain text is only ever held in
memory and passed to sops on stdin; it is never written to disk.
"""

import argparse
import getpass
import os
import secrets
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent


def home() -> Path:
    path = Path(os.environ.get("INFRAFLOW_HOME", Path.home() / ".config" / "infraflow"))
    if REPO in path.resolve().parents or path.resolve() == REPO:
        sys.exit("INFRAFLOW_HOME must be outside the repository.")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def recipient(key: Path) -> str:
    if not key.exists():
        subprocess.run(["age-keygen", "-o", str(key)], check=True, capture_output=True)
        key.chmod(0o600)
    out = subprocess.run(["age-keygen", "-y", str(key)], check=True, capture_output=True, text=True)
    return out.stdout.strip()


def load(path: Path, env: dict) -> dict:
    if not path.exists():
        return {}
    out = subprocess.run(["sops", "decrypt", str(path)], check=True, capture_output=True, text=True, env=env)
    return yaml.safe_load(out.stdout) or {}


def save(path: Path, data: dict, age_recipient: str, env: dict) -> None:
    plain = yaml.safe_dump(data, sort_keys=True)
    out = subprocess.run(
        ["sops", "encrypt", "--age", age_recipient, "--input-type", "yaml", "--output-type", "yaml",
         "--filename-override", path.name],
        input=plain, check=True, capture_output=True, text=True, env=env,
    )
    tmp = path.with_suffix(".tmp")
    tmp.write_text(out.stdout)
    tmp.chmod(0o600)
    tmp.replace(path)


def app_secrets() -> list[str]:
    names = []
    for definition in sorted((REPO / "services" / "applications").glob("*/service.yml")):
        service = definition.parent.name
        for item in yaml.safe_load(definition.read_text()).get("secrets", []):
            names.append(f"{service}_{item}")
    return names


def ask(prompt: str, interactive: bool) -> str:
    if not interactive:
        return ""
    return getpass.getpass(prompt).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--non-interactive", action="store_true", help="never prompt; use the environment only")
    args = parser.parse_args()
    interactive = not args.non_interactive and sys.stdin.isatty()

    base = home()
    key = base / "age.key"
    env = dict(os.environ, SOPS_AGE_KEY_FILE=str(key))
    age_recipient = recipient(key)
    path = base / "secrets.sops.yaml"
    data = load(path, env)
    added = []

    for name in app_secrets():
        if not data.get(name):
            data[name] = secrets.token_hex(32)
            added.append(name)

    if not data.get("tailscale_auth_key"):
        value = os.environ.get("TAILSCALE_AUTH_KEY") or ask(
            "Tailscale auth key (one-off, pre-approved, tag:server; empty to skip): ", interactive)
        if value:
            data["tailscale_auth_key"] = value
            added.append("tailscale_auth_key")

    if not data.get("dns_provider_env"):
        raw = os.environ.get("DNS_PROVIDER_ENV") or ask(
            "DNS provider credentials as NAME=value[,NAME2=value2] (empty to skip): ", interactive)
        pairs = dict(item.split("=", 1) for item in raw.split(",") if "=" in item)
        if pairs:
            data["dns_provider_env"] = pairs
            added.append("dns_provider_env")

    save(path, data, age_recipient, env)
    print(f"Secrets file: {path}")
    print("Added: " + (", ".join(added) if added else "nothing, all present"))


if __name__ == "__main__":
    main()
