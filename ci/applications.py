#!/usr/bin/env python3
"""What the tests need to know about the applications.

  applications.py switches [NAME...]  the `applications` setting with only the
                                      named ones on, as JSON
  applications.py checks NAME...      one line per address to test: application,
                                      subdomain, path and expected text (tabs)
  applications.py lint                every application has a switch in a lab.yml,
                                      a step in main.yml that obeys it, and a
                                      place in the CI test matrix
"""

import json
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
FOLDERS = {path.parent.name: yaml.safe_load(path.read_text())
           for path in sorted((REPO / "services" / "applications").glob("*/service.yml"))}
# Always on: every site needs them.
ENTRY = {"lego", "nginx"}


def switches(on: list[str]) -> None:
    unknown = set(on) - set(FOLDERS)
    if unknown:
        sys.exit(f"No such application: {', '.join(sorted(unknown))}")
    print(json.dumps({name: name in on for name in FOLDERS if name not in ENTRY}))


def checks(names: list[str]) -> None:
    for name in names:
        for site in [FOLDERS[name], *FOLDERS[name].get("more_sites", [])]:
            if check := site.get("check"):
                print(name, site["subdomain"], check["path"], check["expect"], sep="\t")


def lint() -> None:
    # The name is also the start of its secrets' and settings' names.
    problems = [f"services/applications/{name}: use only small letters and digits"
                for name in FOLDERS if not re.fullmatch(r"[a-z][a-z0-9]*", name)]
    switched, stepped = {}, {}
    for play in yaml.safe_load((REPO / "main.yml").read_text()):
        settings = {}
        for path in play["vars_files"]:
            settings.update(yaml.safe_load((REPO / path).read_text()))
        switched[play["hosts"]] = set(settings.get("applications") or {})
        steps = [task for task in play["tasks"]
                 if task.get("ansible.builtin.import_tasks") == "services/applications/deploy.yml"]
        stepped[play["hosts"]] = {task["vars"]["app"] for task in steps} - ENTRY
        problems += [f"main.yml: the step of {task['vars']['app']} needs `when: applications.{task['vars']['app']}`"
                     for task in steps if task["vars"]["app"] not in ENTRY
                     and task.get("when") != f"applications.{task['vars']['app']}"]
    for host in switched:
        problems += [f"{host}: {name} has a step or a switch, but not both"
                     for name in sorted(switched[host] ^ stepped[host])]
    tested = set(re.findall(r"[\w-]+", " ".join(
        yaml.safe_load((REPO / ".github/workflows/ci.yml").read_text())["jobs"]["test"]["strategy"]["matrix"]["applications"])))
    problems += [f".github/workflows/ci.yml: no test runs {name}" for name in sorted(set(FOLDERS) - ENTRY - tested)]
    problems += [f"{name} is not on any machine" for name in sorted(set(FOLDERS) - ENTRY - set().union(*stepped.values()))]
    if problems:
        sys.exit("\n".join(problems))
    print("applications ok")


if __name__ == "__main__":
    command, names = sys.argv[1], sys.argv[2:]
    {"switches": switches, "checks": checks, "lint": lambda _: lint()}[command](names)
