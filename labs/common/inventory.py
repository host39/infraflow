#!/usr/bin/env python3
"""Ansible inventory built from the labs folder.

Every labs/<name>/lab.yml is one machine (an Ansible host named <name>), in
the group of its kind (`server` -> servers, `client` -> clients).
labs/common/settings.yml holds the settings every lab shares.

The labs folder is this repository's labs/ by default; set INFRAFLOW_LABS to
use another one, for example a private copy with your real machines.

Usage (Ansible calls it): inventory.py --list | --host NAME
"""

import json
import os
import sys
from pathlib import Path

import yaml

KINDS = {"server": "servers", "client": "clients"}


def labs_dir() -> Path:
    default = Path(__file__).resolve().parent.parent
    return Path(os.environ.get("INFRAFLOW_LABS") or default).expanduser().resolve()


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def inventory() -> dict:
    root = labs_dir()
    groups = {group: {"hosts": []} for group in KINDS.values()}
    hostvars = {}
    for path in sorted(root.glob("*/lab.yml")):
        name, lab = path.parent.name, load(path)
        kind = lab.get("kind")
        if kind not in KINDS:
            sys.exit(f"{path}: kind must be one of {', '.join(KINDS)}")
        services = lab.get("services") or {}
        variables = {
            "infraflow_platform": services.get("platform") or [],
            "infraflow_applications": services.get("applications") or [],
        }
        connection = lab.get("connection") or {}
        if "host" in connection:
            variables["ansible_host"] = connection["host"]
        if "user" in connection:
            variables["ansible_user"] = connection["user"]
        variables.update(lab.get("settings") or {})
        groups[KINDS[kind]]["hosts"].append(name)
        hostvars[name] = variables
    shared = root / "common" / "settings.yml"
    groups["all"] = {"vars": load(shared) if shared.exists() else {},
                     "children": list(KINDS.values())}
    groups["_meta"] = {"hostvars": hostvars}
    return groups


def main() -> None:
    data = inventory()
    if len(sys.argv) > 2 and sys.argv[1] == "--host":
        print(json.dumps(data["_meta"]["hostvars"].get(sys.argv[2], {})))
    else:
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
