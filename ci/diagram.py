#!/usr/bin/env python3
"""Draw the infrastructure diagram (SVG) for an inventory.

Reads the labs (labs/<name>/lab.yml: each machine and what it runs, and
labs/common/settings.yml: the lab domain) and each application's service.yml
and compose.yaml, so the diagram always matches the configuration. The layout is a fixed grid, so the drawing grows
downwards as machines and services are added and nothing ever overlaps:

- left: the tailnet's client devices, joined by one bus to every server;
- middle: one card per server with its entry point, its certificate client
  and its application cards in three columns, one row per container;
- right: what the machines reach on the internet, with one arrow from each
  kind of machine that really talks to it.

The SVG carries its own light and dark colors (prefers-color-scheme), uses
system fonts, and shortens long names with an ellipsis and a tooltip.

Usage: diagram.py [LABS_DIR [APPLICATIONS_DIR]] > infrastructure.svg
"""

import re
import sys
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
JINJA = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.S)

# Canvas and grid, in pixels.
WIDTH = 1560
MARGIN = 32
HEADER = 112
CLIENT_X, CLIENT_W, CLIENT_H, CLIENT_GAP = 56, 236, 60, 14
BUS_X = 320
SERVER_X, SERVER_W = 352, 760
# Two outbound buses right of the tailnet: servers' and clients'.
OUT_BUS_X = SERVER_X + SERVER_W + 34
CLIENT_BUS_X = OUT_BUS_X + 14
OUT_X = CLIENT_BUS_X + 110
OUT_W, OUT_H, OUT_GAP = WIDTH - MARGIN - OUT_X, 60, 16
PAD = 20
COLUMNS = 3
GAP = 16
CARD_W = (SERVER_W - 2 * PAD - (COLUMNS - 1) * GAP) // COLUMNS
ROW_H = 40
EDGE_H = 64

# Average glyph widths as a share of the font size, kept generous so the
# shortened text fits with any common system font.
SANS, MONO = 0.58, 0.62

STYLE = """
.bg{fill:#ffffff}
.title{fill:#0f172a;font:700 28px var(--sans)}
.sub{fill:#475569;font:500 14px var(--sans)}
.region{fill:#f0f9ff;stroke:#7dd3fc;stroke-width:1.5;stroke-dasharray:6 5}
.region-label{fill:#0369a1;font:700 13px var(--sans)}
.region-note{fill:#0369a1;font:500 12px var(--sans)}
.card{fill:#ffffff;stroke:#cbd5e1;stroke-width:1}
.server{fill:#f8fafc;stroke:#94a3b8;stroke-width:1.5}
.server-head{fill:#e2e8f0}
.edge{fill:#ffffff;stroke:#38bdf8;stroke-width:1.5}
.outside{fill:#fffbeb;stroke:#f59e0b;stroke-width:1.2;stroke-dasharray:4 3}
.name{fill:#0f172a;font:650 14px var(--sans)}
.big{fill:#0f172a;font:700 17px var(--sans)}
.meta{fill:#64748b;font:500 12px var(--sans)}
.mono{fill:#475569;font:500 11.5px var(--mono)}
.section{fill:#64748b;font:700 12px var(--sans)}
.badge{fill:#ffffff;stroke:#cbd5e1}
.boxed{fill:#e0efff;stroke:#3b82f6;stroke-width:1.5;stroke-dasharray:7 4}
.box-label{fill:#1d4ed8;font:700 15px var(--sans)}
.hostbox{fill:#f1f5e9;stroke:#a3b18a;stroke-width:1.3}
.host-label{fill:#4d5b2f;font:700 15px var(--sans)}
.out-client{fill:none;stroke:#9333ea;stroke-width:1.6;stroke-dasharray:2 4}.arrow-client{fill:#9333ea}
.badge-text{fill:#334155;font:600 11px var(--sans)}
.rule{stroke:#e2e8f0;stroke-width:1}
.icon{fill:none;stroke:#334155;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.link{fill:none;stroke:#0284c7;stroke-width:2}
.out{fill:none;stroke:#d97706;stroke-width:1.6;stroke-dasharray:5 4}
.route{fill:none;stroke:#0284c7;stroke-width:1.5;stroke-dasharray:2 4}
.link-label{fill:#0369a1;font:600 11px var(--sans)}
.out-label{fill:#b45309;font:600 11px var(--sans)}
.client-label{fill:#7e22ce;font:600 11px var(--sans)}
.pill{fill:#ffffff}
.logo-tailscale{fill:#242424}.logo-docker{fill:#1d63ed}.logo-nginx{fill:#009639}.logo-nextcloud{fill:#0082c9}.logo-postgresql{fill:#4169e1}
.app{fill:#2563eb}.database{fill:#7c3aed}.cache{fill:#db2777}.worker{fill:#059669}
.arrow-link{fill:#0284c7}.arrow-out{fill:#d97706}
@media (prefers-color-scheme:dark){
.bg{fill:#0d1117}
.title{fill:#f1f5f9}.sub{fill:#94a3b8}
.region{fill:#0b1d2b;stroke:#0e7490}
.region-label,.region-note{fill:#67e8f9}
.card{fill:#161b22;stroke:#30363d}
.server{fill:#0f141a;stroke:#3d4652}
.server-head{fill:#1c232c}
.edge{fill:#161b22;stroke:#0ea5e9}
.outside{fill:#1f1a0e;stroke:#b45309}
.name,.big{fill:#e6edf3}
.meta,.section{fill:#8b949e}
.mono{fill:#a5b1c2}
.badge{fill:#161b22;stroke:#30363d}
.boxed{fill:#0c1a2e;stroke:#3b82f6}.box-label{fill:#93c5fd}
.hostbox{fill:#161b12;stroke:#5b6b3a}.host-label{fill:#c5d89a}
.out-client{stroke:#c084fc}.arrow-client{fill:#c084fc}.badge-text{fill:#c9d1d9}
.rule{stroke:#30363d}
.icon{stroke:#c9d1d9}
.link,.route{stroke:#38bdf8}.arrow-link{fill:#38bdf8}.link-label{fill:#7dd3fc}
.out{stroke:#f59e0b}.arrow-out{fill:#f59e0b}.out-label{fill:#fbbf24}.client-label{fill:#d8b4fe}
.pill{fill:#0d1117}
.logo-tailscale{fill:#f1f5f9}.logo-docker{fill:#4c8dff}.logo-nginx{fill:#22c55e}.logo-nextcloud{fill:#38a8f0}.logo-postgresql{fill:#7b9ff0}
.app{fill:#60a5fa}.database{fill:#a78bfa}.cache{fill:#f472b6}.worker{fill:#34d399}
}
"""

# Parts that run directly on the host, not in a container, keyed by the
# service (platform or application) that installs them.
HOST_PARTS = [
    ("firewall", "nftables Firewall", "shield"),
    ("system", "Security Updates", "refresh"),
    ("ssh", "SSH, Keys Only", "lock"),
    ("tailscale", "Tailscale", "tailscale"),
    ("docker", "Docker Engine", "docker"),
    ("lego", "Daily Renewal Timer", "clock"),
]

# What a client's card names, from its platform services.
CLIENT_PARTS = {"desktop": "KDE Plasma"}

# Product logos from Simple Icons (docs/LOGOS.md), drawn in each brand's color.
LOGOS = {path.stem: re.search(r' d="([^"]+)"', path.read_text()).group(1)
         for path in sorted((REPO / "ci" / "logos").glob("*.svg"))}

ICONS = {
    "laptop": "M4 5h16v10H4zM2 19h20",
    "server": "M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    "lock": "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4M12 15v2",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "dns": "M4 6h16M4 12h16M4 18h10",
    "refresh": "M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7",
    "clock": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2",
}


@dataclass
class Container:
    name: str
    image: str
    role: str


@dataclass
class Service:
    key: str
    name: str
    fqdn: str
    containers: list[Container] = field(default_factory=list)

    @property
    def height(self) -> int:
        return 58 + ROW_H * len(self.containers) + 6


def fit(text: str, size: float, width: float, ratio: float = SANS) -> str:
    """Shortens text to fit a width, ending it with an ellipsis."""
    limit = max(1, int(width / (size * ratio)))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def text(x, y, value, cls, width=None, size=14, ratio=SANS, anchor="start") -> str:
    shown = fit(value, size, width, ratio) if width else value
    tip = f"<title>{escape(value)}</title>" if shown != value else ""
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{tip}{escape(shown)}</text>'


def rect(x, y, w, h, cls, r=10) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" class="{cls}"/>'


def icon(name, x, y, size=20) -> str:
    """A line icon, or a product logo when one is in ci/logos (Simple Icons, docs/LOGOS.md)."""
    scale = size / 24
    if name in LOGOS:
        return f'<path transform="translate({x} {y}) scale({scale:g})" d="{LOGOS[name]}" class="logo-{name}"/>'
    return f'<path transform="translate({x} {y}) scale({scale:g})" d="{ICONS[name]}" class="icon"/>'


def badge(x, y, label, icon_name=None) -> tuple[str, int]:
    w = int(len(label) * 11 * SANS) + (34 if icon_name else 18)
    parts = [rect(x, y, w, 24, "badge", 12)]
    if icon_name:
        parts.append(icon(icon_name, x + 8, y + 5, 14))
    parts.append(text(x + (26 if icon_name else 9), y + 16, label, "badge-text"))
    return "".join(parts), w


def path(points, cls, marker=None) -> str:
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    end = f' marker-end="url(#{marker})"' if marker else ""
    return f'<path d="{d}" class="{cls}"{end}/>'


def role(key: str, spec: dict) -> str:
    image = spec.get("image", "").lower()
    command = " ".join(map(str, [spec.get("entrypoint", ""), spec.get("command", "")])).lower()
    if re.search(r"postgres|mariadb|mysql|mongo", image):
        return "database"
    if re.search(r"valkey|redis|memcached|keydb", image):
        return "cache"
    if re.search(r"cron|worker|queue|job", key + " " + command):
        return "worker"
    return "app"


def short_image(image: str) -> str:
    name = image.split("@")[0]
    repo, _, tag = name.rpartition(":") if ":" in name.split("/")[-1] else (name, "", "")
    return f"{repo.split('/')[-1]}:{tag}" if tag else repo.split("/")[-1]


def load_service(services: Path, key: str, domain: str) -> Service:
    definition = yaml.safe_load((services / key / "service.yml").read_text())
    # The compose file is a Jinja template that is also valid YAML; the
    # placeholders only fill values the diagram does not show.
    compose = yaml.safe_load(JINJA.sub("x", (services / key / "compose.yaml").read_text()))
    service = Service(key, definition.get("name", key), f"{definition['subdomain']}.{domain}")
    for name, spec in (compose.get("services") or {}).items():
        service.containers.append(Container(name, short_image(spec.get("image", "")), role(name, spec)))
    return service



def draw_service(service: Service, x: int, y: int) -> list[str]:
    out = [rect(x, y, CARD_W, service.height, "card", 10)]
    logo = service.key if service.key in LOGOS else None
    shift = 28 if logo else 0
    if logo:
        out.append(icon(logo, x + 14, y + 13, 20))
    out.append(text(x + 14 + shift, y + 24, service.name, "name", CARD_W - 28 - shift))
    out.append(text(x + 14 + shift, y + 42, service.fqdn, "meta", CARD_W - 28 - shift, size=12))
    out.append(f'<line x1="{x + 1}" y1="{y + 52}" x2="{x + CARD_W - 1}" y2="{y + 52}" class="rule"/>')
    for index, container in enumerate(service.containers):
        row = y + 56 + ROW_H * index
        out.append(f'<circle cx="{x + 18}" cy="{row + 13}" r="4.5" class="{container.role}"><title>{container.role}</title></circle>')
        out.append(text(x + 30, row + 17, container.name, "badge-text", CARD_W - 44, size=11))
        out.append(text(x + 30, row + 32, container.image, "mono", CARD_W - 44, size=11.5, ratio=MONO))
    return out


def draw_server(name: str, installed: list[str], services: list[Service], domain: str, y: int) -> tuple[list[str], int, dict]:
    """Returns the drawing, its height and the anchor points of its links."""
    out = []
    top = y
    # Header.
    head_h = 60
    body = []
    body.append(icon("server", SERVER_X + PAD, y + 19, 22))
    body.append(text(SERVER_X + PAD + 34, y + 27, name, "big", 400, size=17))
    body.append(text(SERVER_X + PAD + 34, y + 45, "Server · Debian", "meta", 400, size=12))
    y += head_h + 16

    # What runs directly on the host, outside any container.
    host_top = y - 6
    host = len(body)
    body.append(text(SERVER_X + PAD, y + 12, "Host (Plain Linux)", "host-label"))
    y += 24
    bx = SERVER_X + PAD
    for service, label, icon_name in HOST_PARTS:
        if service not in installed:
            continue
        width = int(len(label) * 11 * SANS) + 34
        if bx + width > SERVER_X + SERVER_W - PAD:
            bx, y = SERVER_X + PAD, y + 32
        markup, _ = badge(bx, y, label, icon_name)
        body.append(markup)
        bx += width + 8
    y += 24 + 14
    body.insert(host, rect(SERVER_X + 10, host_top, SERVER_W - 20, y - host_top, "hostbox", 12))
    y += 14

    # Everything below runs in Docker containers, and nothing else does.
    box_top = y
    y += 48
    box = len(body)
    body.append(icon("docker", SERVER_X + PAD, box_top + 11, 20))
    body.append(text(SERVER_X + PAD + 28, box_top + 27, "Docker (Containers Only)", "box-label"))
    body.append(text(SERVER_X + PAD, y + 4, "Edge", "section"))
    y += 14
    half = (SERVER_W - 2 * PAD - GAP) // 2
    nginx_x, lego_x = SERVER_X + PAD, SERVER_X + PAD + half + GAP
    body.append(rect(nginx_x, y, half, EDGE_H, "edge", 10))
    body.append(icon("nginx", nginx_x + 14, y + 21, 22))
    body.append(text(nginx_x + 48, y + 28, "Entry Point (nginx)", "name", half - 60))
    body.append(text(nginx_x + 48, y + 47, "TLS 1.3, X25519MLKEM768, Routes by Name", "meta", half - 60, size=12))
    body.append(rect(lego_x, y, half, EDGE_H, "edge", 10))
    body.append(icon("lock", lego_x + 14, y + 20, 22))
    body.append(text(lego_x + 48, y + 28, "Certificates (lego)", "name", half - 60))
    body.append(text(lego_x + 48, y + 47, f"*.{domain}, Run Daily by the Host", "meta", half - 60, size=12))
    anchors = {"nginx": (nginx_x, y + EDGE_H // 2), "out": (SERVER_X + SERVER_W, top + 30)}
    route_top = y + EDGE_H
    y += EDGE_H + 30

    # Services, three per row; a row is as tall as its tallest card.
    body.append(text(SERVER_X + PAD, y + 4, f"Applications · {len(services)}", "section"))
    y += 14
    route_x = nginx_x + 150
    body.append(path([(route_x, route_top), (route_x, y - 6)], "route", "arrow-link"))
    body.append(text(route_x + 10, y - 12, "Routes Each Name to Its Application", "link-label", 300, size=11))
    # Masonry: each card goes into the shortest column, in lab order.
    columns = [y] * COLUMNS
    for service in services:
        column = columns.index(min(columns))
        body += draw_service(service, SERVER_X + PAD + column * (CARD_W + GAP), columns[column])
        columns[column] += service.height + GAP
    y = max(columns)
    if not services:
        body.append(text(SERVER_X + PAD, y + 16, "No Applications Yet", "meta", size=12))
        y += 30 + GAP
    body.insert(box, rect(SERVER_X + 10, box_top, SERVER_W - 20, y - GAP + 12 - box_top, "boxed", 12))
    y += 6
    height = y - top + PAD - GAP
    out.append(rect(SERVER_X, top, SERVER_W, height, "server", 14))
    out.append(f'<path d="M{SERVER_X} {top + head_h} V{top + 14} a14 14 0 0 1 14 -14 H{SERVER_X + SERVER_W - 14} '
               f'a14 14 0 0 1 14 14 V{top + head_h} Z" class="server-head"/>')
    out += body
    return out, height, anchors


def main() -> None:
    labs = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "labs"
    services_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "services" / "applications"
    domain = yaml.safe_load((labs / "common" / "settings.yml").read_text())["infraflow_domain"]
    machines = {path.parent.name: yaml.safe_load(path.read_text()) for path in sorted(labs.glob("*/lab.yml"))}
    servers = {name: lab for name, lab in machines.items() if lab.get("kind") == "server"}
    clients = [name for name, lab in machines.items() if lab.get("kind") == "client"]

    body = []
    region_top = HEADER
    y = region_top + 56

    # Servers, stacked.
    server_anchors = []
    for name, lab in servers.items():
        applications = (lab.get("services") or {}).get("applications") or []
        # lego and nginx have no subdomain: the edge row draws them.
        enabled = [load_service(services_dir, key, domain) for key in applications
                   if "subdomain" in yaml.safe_load((services_dir / key / "service.yml").read_text())]
        platform = (lab.get("services") or {}).get("platform") or []
        drawing, height, anchors = draw_server(name, platform + applications, enabled, domain, y)
        body += drawing
        server_anchors.append(anchors)
        y += height + 28
    servers_bottom = y - 28

    # Clients, joined by one bus to every server's entry point.
    cy = region_top + 56
    client_top = cy
    client_points = []
    for name in clients:
        body.append(rect(CLIENT_X, cy, CLIENT_W, CLIENT_H, "card", 12))
        body.append(icon("laptop", CLIENT_X + 14, cy + 19, 22))
        body.append(text(CLIENT_X + 48, cy + 27, name, "name", CLIENT_W - 60))
        platform = (machines[name].get("services") or {}).get("platform") or []
        shown = [label for part, label in CLIENT_PARTS.items() if part in platform]
        body.append(text(CLIENT_X + 48, cy + 45, " · ".join(["Client"] + shown), "meta", CLIENT_W - 60, size=12))
        client_points.append(cy + CLIENT_H // 2)
        cy += CLIENT_H + CLIENT_GAP
    clients_bottom = cy - CLIENT_GAP
    links = []
    if client_points and server_anchors:
        ys = client_points + [a["nginx"][1] for a in server_anchors]
        for point in client_points:
            links.append(path([(CLIENT_X + CLIENT_W, point), (BUS_X, point)], "link"))
        links.append(path([(BUS_X, min(ys)), (BUS_X, max(ys))], "link"))
        for anchors in server_anchors:
            nx, ny = anchors["nginx"]
            links.append(path([(BUS_X, ny), (nx - 2, ny)], "link", "arrow-link"))
        links.append(text(CLIENT_X + CLIENT_W + 6, client_points[0] - 8, "HTTPS", "link-label"))

    region_bottom = max(servers_bottom, clients_bottom) + 28
    region_right = SERVER_X + SERVER_W + 16
    region = [rect(MARGIN, region_top, region_right - MARGIN, region_bottom - region_top, "region", 18),
              text(MARGIN + 20, region_top + 28, "Tailscale Tailnet", "region-label"),
              text(MARGIN + 150, region_top + 28, "The Only Way In: Every Listener Is on a Tailnet Address",
                   "region-note", 600, size=12)]

    # Outbound: each outside service, and which kinds of machine reach it
    # (what the code does: lego, Docker, apt and tailscaled on servers; name
    # lookups, the Tailscale app and apt on clients).
    outside = [
        ("Let's Encrypt", "Certificate Authority", "lock", "Get Certificate", None),
        ("DNS Provider", "Wildcard A, Challenge TXT", "dns", "Challenge TXT", "Name Lookups"),
        ("Tailscale", "Coordination Server", "tailscale", "Tailnet Login", "Tailnet Login"),
        ("Image Registries", "Pinned Container Images", "docker", "Pull Images", None),
        ("Package Repositories", "Debian and Vendor Repositories", "globe", "apt Updates", "apt Updates"),
    ]
    oy = region_top + 56
    server_points, client_points_out = [], []
    body.append(text(OUT_X, region_top + 28, "Internet · Outbound Only", "section"))
    outbound = []
    for title, note, icon_name, from_server, from_client in outside:
        body.append(rect(OUT_X, oy, OUT_W, OUT_H, "outside", 10))
        body.append(icon(icon_name, OUT_X + 14, oy + 19, 22))
        body.append(text(OUT_X + 48, oy + 26, title, "name", OUT_W - 60))
        body.append(text(OUT_X + 48, oy + 44, note, "meta", OUT_W - 60, size=12))
        both = from_server and from_client and client_points
        if from_server and server_anchors:
            py = oy + (OUT_H // 2 - 7 if both else OUT_H // 2)
            server_points.append(py)
            outbound.append(path([(OUT_BUS_X, py), (OUT_X - 2, py)], "out", "arrow-out"))
            outbound.append(text(CLIENT_BUS_X + 8, py - 5, from_server, "out-label"))
        if from_client and client_points:
            py = oy + (OUT_H // 2 + 15 if both else OUT_H // 2)
            client_points_out.append(py)
            outbound.append(path([(CLIENT_BUS_X, py), (OUT_X - 2, py)], "out-client", "arrow-client"))
            outbound.append(text(CLIENT_BUS_X + 8, py - 5, from_client, "client-label"))
        oy += OUT_H + OUT_GAP
    if server_anchors and server_points:
        for anchors in server_anchors:
            sx, sy = anchors["out"]
            outbound.append(path([(sx, sy), (OUT_BUS_X, sy)], "out"))
        ys = server_points + [a["out"][1] for a in server_anchors]
        outbound.append(path([(OUT_BUS_X, min(ys)), (OUT_BUS_X, max(ys))], "out"))
    if client_points and client_points_out:
        # Clients reach the internet over a lane above the servers.
        lane = region_top + 42
        outbound.append(path([(CLIENT_X + CLIENT_W // 2, client_top), (CLIENT_X + CLIENT_W // 2, lane),
                              (CLIENT_BUS_X, lane), (CLIENT_BUS_X, max(client_points_out))], "out-client"))

    # Legend, in two rows: lines, then areas and container roles.
    ly = max(region_bottom, oy) + 36
    legend = [f'<line x1="{MARGIN}" y1="{ly - 18}" x2="{WIDTH - MARGIN}" y2="{ly - 18}" class="rule"/>']
    lx = MARGIN
    for cls, marker, label in (("link", "arrow-link", "Tailnet Traffic (HTTPS)"),
                               ("out", "arrow-out", "Outbound From Servers"),
                               ("out-client", "arrow-client", "Outbound From Clients"),
                               ("route", None, "nginx Routes Each Name to Its Application")):
        legend.append(path([(lx, ly), (lx + 34, ly)], cls, marker))
        legend.append(text(lx + 44, ly + 4, label, "meta", size=12))
        lx += 44 + int(len(label) * 12 * 0.55) + 36
    legend.append(text(WIDTH - MARGIN, ly + 4, "Generated by make diagram", "meta", size=12, anchor="end"))
    ly += 28
    lx = MARGIN
    for cls, label in (("hostbox", "Host (Plain Linux)"), ("boxed", "Docker (Containers Only)")):
        legend.append(rect(lx, ly - 8, 34, 16, cls, 5))
        legend.append(text(lx + 44, ly + 4, label, "meta", size=12))
        lx += 44 + int(len(label) * 12 * 0.55) + 36
    for kind in ("app", "database", "cache", "worker"):
        legend.append(f'<circle cx="{lx + 5}" cy="{ly}" r="4.5" class="{kind}"/>')
        label = f"{kind.title()} Container"
        legend.append(text(lx + 16, ly + 4, label, "meta", size=12))
        lx += 16 + int(len(label) * 12 * 0.55) + 30
    height = ly + 28

    machines = f"{len(servers)} server{'s' * (len(servers) != 1)}, {len(clients)} client{'s' * (len(clients) != 1)}"
    count = sum(len((lab.get("services") or {}).get("applications") or []) for lab in servers.values())
    header = [text(MARGIN, 52, "Infraflow", "title"),
              text(MARGIN, 80, f"{domain} · {machines} · {count} application{'s' * (count != 1)}", "sub")]

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" '
        f'role="img" aria-labelledby="t">',
        f'<title id="t">Infraflow infrastructure for {escape(domain)}</title>',
        '<style>:root{--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,"Helvetica Neue",Arial,sans-serif;'
        '--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}'
        + "".join(line.strip() for line in STYLE.strip().splitlines()) + "</style>",
        "<defs>",
        '<marker id="arrow-link" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L10 5L0 10z" class="arrow-link"/></marker>',
        '<marker id="arrow-out" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L10 5L0 10z" class="arrow-out"/></marker>',
        '<marker id="arrow-client" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L10 5L0 10z" class="arrow-client"/></marker>',
        "</defs>",
        rect(0, 0, WIDTH, height, "bg", 0),
        *header, *region, *links, *outbound, *body, *legend,
        "</svg>",
    ]
    print("\n".join(svg))


if __name__ == "__main__":
    main()
