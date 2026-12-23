#!/usr/bin/env python3
"""Scans every pinned image for critical vulnerabilities that already have a fix.

Lists them all as Markdown, in the check's summary and in
.cache/vulnerabilities.md. Fails only for the images everything depends on or
the internet reaches; for the others see docs/UPDATES.md.
"""

import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORT = ROOT / ".cache/vulnerabilities.md"
BLOCKING = {"nginx", "goacme/lego", "headscale/headscale", "postgres", "valkey/valkey"}


def pinned_images() -> list[str]:
    images = set()
    for folder in ("services", "ci"):
        for path in (ROOT / folder).rglob("*.y*ml"):
            images |= set(re.findall(r"^\s*image:\s*(\S+@sha256:[0-9a-f]{64})", path.read_text(), re.M))
    return sorted(images)


def scan(image: str) -> list[dict]:
    """The critical findings of an image, one per vulnerability."""
    command = ["trivy", "image", "--quiet", "--ignore-unfixed", "--scanners", "vuln", "--severity", "CRITICAL",
               "--ignorefile", ".trivyignore.yaml", "--timeout", "15m",
               "--cache-backend", "memory",  # the one on disk serves a single scan at a time
               "--format", "json", image]
    for _ in range(3):  # registries refuse a download now and then
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if result.returncode == 0:
            break
    else:
        sys.exit(f"Could not scan {image}:\n{result.stderr}")
    found: dict[str, dict] = {}
    for part in json.loads(result.stdout).get("Results") or []:
        for item in part.get("Vulnerabilities") or []:
            entry = found.setdefault(item["VulnerabilityID"], {
                "title": item.get("Title") or "No description", "url": item.get("PrimaryURL", ""), "packages": set()})
            entry["packages"].add(f"{item['PkgName']} {item['InstalledVersion']} (fixed in {item['FixedVersion']})")
    return [{"id": key, **found[key]} for key in sorted(found)]


def short(image: str) -> str:
    return image.partition("@")[0]


def repository(image: str) -> str:
    return short(image).rpartition(":")[0]


def markdown(found: dict[str, list[dict]]) -> str:
    lines = ["## Critical Vulnerabilities With a Fix", "",
             "Only the makers of these images can include the fix. A newer image may have it.", ""]
    for image, findings in found.items():
        lines += [f"### `{short(image)}`", "", "| Vulnerability | What It Is | Where |", "| --- | --- | --- |"]
        for item in findings:
            cells = [f"[{item['id']}]({item['url']})", item["title"], "<br>".join(sorted(item["packages"]))]
            lines.append("| " + " | ".join(re.sub(r"\s+", " ", cell).replace("|", "\\|") for cell in cells) + " |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    images = pinned_images()
    # Fetched once, before the scans share it.
    subprocess.run(["trivy", "image", "--quiet", "--download-db-only"], check=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        found = dict(zip(images, pool.map(scan, images)))
    for image in images:
        print(f"{short(image)}: {len(found[image])}")
    report = markdown({image: findings for image, findings in found.items() if findings})
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        pathlib.Path(summary).write_text(report)
    if blocked := [short(image) for image in images if found[image] and repository(image) in BLOCKING]:
        sys.exit(f"Update these first, everything depends on them: {', '.join(blocked)}")


if __name__ == "__main__":
    main()
