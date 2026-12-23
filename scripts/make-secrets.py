#!/usr/bin/env python3
"""Create or complete the encrypted secrets file on the deployer.

Everything lives in INFRAFLOW_HOME (default ~/.config/infraflow), outside the
repository:

  age.key             the age identity that opens the secrets (mode 0600)
  secrets.sops.yaml   the secrets, encrypted with SOPS to that identity

Missing passwords are generated for the applications switched on in
labs/<machine>/lab.yml (or named with --applications). Files an application
needs from you (provided: in its service.yml) are asked for by path, or read
from the path in a variable such as JELLYFIN_VPN_CONFIG. The Tailscale auth key and the DNS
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


def switched_on() -> set[str]:
    """The applications that are true in any machine's lab.yml."""
    on = set()
    for lab in (REPO / "labs").glob("*/lab.yml"):
        applications = (yaml.safe_load(lab.read_text()) or {}).get("applications") or {}
        on |= {name for name, value in applications.items() if value}
    return on


def app_secrets(applications: set[str]) -> tuple[list[str], dict[str, str]]:
    """The secrets to generate, and the ones to ask for with what they are."""
    generated, provided = [], {}
    for app in sorted(applications):
        definition = yaml.safe_load((REPO / "services" / "applications" / app / "service.yml").read_text())
        generated += [f"{app}_{item}" for item in definition.get("secrets", [])]
        provided |= {f"{app}_{item}": about for item, about in definition.get("provided", {}).items()}
    return generated, provided


def ask(prompt: str, interactive: bool) -> str:
    if not interactive:
        return ""
    return getpass.getpass(prompt).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--non-interactive", action="store_true", help="never prompt; use the environment only")
    parser.add_argument("--applications", nargs="*", metavar="NAME",
                        help="only these applications, instead of the ones switched on in labs/")
    args = parser.parse_args()
    applications = switched_on() if args.applications is None else set(args.applications)
    interactive = not args.non_interactive and sys.stdin.isatty()

    base = home()
    key = base / "age.key"
    env = dict(os.environ, SOPS_AGE_KEY_FILE=str(key))
    age_recipient = recipient(key)
    path = base / "secrets.sops.yaml"
    data = load(path, env)
    added = []

    generated, provided = app_secrets(applications)
    for name in generated:
        if not data.get(name):
            data[name] = secrets.token_hex(32)
            added.append(name)

    for name, about in provided.items():
        if not data.get(name):
            file = os.environ.get(name.upper()) or (
                input(f"{about}, path (empty to skip): ").strip() if interactive else "")
            if file:
                data[name] = Path(file).expanduser().read_text()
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
