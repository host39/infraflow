#!/usr/bin/env python3
"""Fail when a tracked file holds something that looks like a real lab.

The repository is public and must only use placeholders: example.com names,
documentation IP ranges and the example machine names. This flags tailnet
names, IP addresses, email addresses and domains outside an allowlist, and
any term from a personal denylist kept OUTSIDE the repository (one term per
line in the file named by INFRAFLOW_DENYLIST).
"""

import ipaddress
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Documentation ranges, loopback, public resolvers, Tailscale's own ranges
# as written in rules, and the example edge network.
ALLOWED_NETWORKS = [ipaddress.ip_network(n) for n in (
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "127.0.0.0/8", "0.0.0.0/32",
    "1.1.1.1/32", "9.9.9.9/32", "100.64.0.0/32", "100.100.100.100/32", "172.30.39.0/24",
)]
# Public projects and services the docs and code may name.
ALLOWED_DOMAINS = (
    "example.com", "example.net", "example.org", "github.com", "githubusercontent.com", "github.io",
    "docker.com", "docker.io", "tailscale.com", "letsencrypt.org", "cloudflare.com", "nextcloud.com",
    "1984.hosting", "1984.is", "ansible.com", "getsops.io", "age-encryption.org",
    "valkey.io", "postgresql.org", "afraid.org", "acme.sh", "nginx.org", "go-acme.github.io", "pypi.org",
    "trivy.dev", "debian.org", "ghcr.io", "containerd.io", "ente.com",
    "joinpeertube.org",
)
# Placeholders in angle brackets, such as <tailnet>.ts.net, are fine.
TAILNET = re.compile(r"(?<![<\w-])[a-z0-9-]+\.ts\.net\b", re.I)
# A four-part version right after an image's name (tika:3.3.1.0) is no address.
IPV4 = re.compile(r"(?<![\w.])(?<![a-z]:)(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
DOMAIN = re.compile(
    r"(?<![\w@./-])((?:[a-z0-9-]+\.)+(?:com|net|org|io|is|dev|app|me|xyz|cloud|lan|home|local|"
    r"internal|hosting|de|uk|in|eu|sh))\b")
SKIP = {"LICENSE"}


def allowed_domain(name: str) -> bool:
    name = name.lower()
    return any(name == d or name.endswith("." + d) for d in ALLOWED_DOMAINS)


def allowed_ip(text: str) -> bool:
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return True  # four-part version numbers that are not addresses
    return any(address in net for net in ALLOWED_NETWORKS)


def denylist() -> list[str]:
    path = os.environ.get("INFRAFLOW_DENYLIST")
    if not path:
        return []
    return [t.strip().lower() for t in Path(path).read_text().splitlines() if t.strip() and not t.startswith("#")]


def main() -> int:
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO,
                           check=True, capture_output=True, text=True).stdout.split()
    terms = denylist()
    problems = []
    for name in files:
        path = REPO / name
        if name in SKIP or not path.is_file():
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        lower = text.lower()
        for number, line in enumerate(text.splitlines(), 1):
            where = f"{name}:{number}"
            problems += [f"{where}: tailnet name {m}" for m in TAILNET.findall(line)]
            problems += [f"{where}: IP address {m}" for m in IPV4.findall(line) if not allowed_ip(m)]
            problems += [f"{where}: email domain {m}" for m in EMAIL.findall(line)
                         if not allowed_domain(m) and not (IPV4.fullmatch(m) and allowed_ip(m))]
            problems += [f"{where}: domain {m}" for m in DOMAIN.findall(line)
                         if not allowed_domain(m) and not name.endswith(".svg")]
        problems += [f"{name}: denylisted term {t!r}" for t in terms
                     if re.search(r"(?<![\w.-])" + re.escape(t) + r"(?![\w-])", lower)]
    for problem in problems:
        print(problem)
    if problems:
        print(f"\n{len(problems)} finding(s). Use placeholders (docs/LEAK-PREVENTION.md).", file=sys.stderr)
        return 1
    print("Placeholder check passed" + (f" (denylist: {len(terms)} terms)" if terms else " (no denylist set)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
