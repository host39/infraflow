#!/usr/bin/env python3
"""Build the interactive infrastructure diagram (one HTML file).

Reads main.yml (each machine and the steps it runs), inventory.yml (servers
and clients), the machines' settings (labs/) and each application's
service.yml and compose.yaml, so the diagram always matches the
configuration. It writes a model of the machines, what runs where and every
connection between them into page.html, which draws it in the browser.

The page is self-contained: no fonts, scripts or images from elsewhere, so
it works offline and from a file.

Usage: build.py [MAIN_YML [APPLICATIONS_DIR]] > diagram.html
"""

import json
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
JINJA = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.S)
DOCS = "https://github.com/host39/infraflow/blob/main/"

# Product logos from Simple Icons (docs/LOGOS.md): the path and brand color.
LOGOS = {path.stem: re.search(r' d="([^"]+)"', path.read_text()).group(1)
         for path in sorted((REPO / "docs" / "logos").glob("*.svg"))}

# What each kind of connection is; the page offers a filter for each.
TRAFFIC = {
    "tailnet": "Tailnet Traffic",
    "route": "nginx Routes",
    "internal": "Inside a Machine",
    "cert": "Certificates",
    "dns": "DNS",
    "tailscale": "Tailscale Login",
    "registry": "Image Pulls",
    "packages": "Package Updates",
}

# The internet services machines reach, outbound only.
OUTSIDE = {
    "letsencrypt": ("Let's Encrypt", "lock", "Certificate Authority",
                    "The certificate authority. lego asks it for the lab's wildcard certificate and proves "
                    "control of the domain with a DNS record.", "docs/DNS-PROVIDERS.md"),
    "dnsprovider": ("DNS Provider", "dns", "Wildcard Record, Challenge Records",
                    "Holds the lab's public wildcard record, which points at the server's tailnet address, "
                    "and the temporary challenge records lego writes.", "docs/DNS-PROVIDERS.md"),
    "coordination": ("Tailscale Coordination", "tailscale", "Sign-In and Keys",
                     "Hosted Tailscale: signs machines in and hands out keys. Traffic between machines goes "
                     "directly, encrypted with WireGuard.", "docs/TAILSCALE.md"),
    "registries": ("Image Registries", "docker", "Pinned Container Images",
                   "Docker Hub and other registries. Every image is pinned by digest, and Dependabot proposes "
                   "updates after a 7-day cooldown.", "docs/UPDATES.md"),
    "repositories": ("Package Repositories", "globe", "Debian and Vendor apt Repositories",
                     "Debian and the vendor apt repositories (Docker, Tailscale, VSCodium). Security updates "
                     "install by themselves every day.", "docs/UPDATES.md"),
}

# Platform services as they show on a machine's host.
HOST = {
    "system": ("System Basics", "refresh", "Hostname, time zone, locale, clock sync, CPU microcode, common "
               "shell tools and automatic security updates.", "docs/MACHINE-SETUP.md"),
    "hardening": ("Hardening", "shield", "Security updates, kernel settings, AppArmor, the audit log, unused "
                  "services masked, Lynis.", "docs/SECURITY-HARDENING.md"),
    "ssh": ("SSH", "key", None, "docs/MACHINE-SETUP.md"),
    "firewall": ("nftables Firewall", "shield", None, "docs/MACHINE-SETUP.md"),
    "tailscale": ("Tailscale", "tailscale", "Joins the tailnet. Its address is the only one the lab's "
                  "services listen on.", "docs/TAILSCALE.md"),
    "startup": ("Start Order", "clock", "Starts the applications one after another at boot, nginx first, and stops "
                "them cleanly at shutdown.", "docs/ARCHITECTURE.md"),
    "docker": ("Docker Engine", "docker", "Runs every container. Applications reach each other only over "
               "their own networks and the edge network in front of nginx.", "docs/ADDING-SERVICES.md"),
    "desktop": ("KDE Plasma", "desktop", None, "docs/MACHINE-SETUP.md"),
}

ABOUT = {
    ("ssh", "server"): ("Keys only, no root login, allowed users only, post-quantum key exchange.",
                        ["22/tcp, on the tailnet (and the LAN until the first deploy)"]),
    ("ssh", "client"): ("An SSH entry for each server, by its tailnet name. The keys stay yours.", []),
    ("firewall", "server"): ("Inbound only on the tailnet, plus Tailscale's own port. Packets for the "
                             "tailnet address that arrive from the LAN are dropped. Outbound only web, DNS, NTP and "
                             "Tailscale.", []),
    ("ssh", "public"): ("Keys only, no root login, allowed users only, post-quantum key exchange, rate limited.",
                        ["22/tcp, on the tailnet and on the internet"]),
    ("firewall", "public"): ("Inbound from the internet only SSH and Headscale, plus Tailscale's own port. Outbound "
                             "only web, DNS, NTP and Tailscale.", []),
    ("tailscale", "public"): (None, ["41641/udp, direct connections"]),
    ("firewall", "client"): ("Inbound only what the laptop asked for, such as KDE Connect. Outbound only the kinds "
                             "of traffic a laptop needs.", []),
    ("tailscale", "server"): (None, ["41641/udp, direct connections"]),
    ("tailscale", "client"): (None, ["41641/udp, direct connections"]),
}

PORTS = {"database": {"postgres": "5432/tcp", "mariadb": "3306/tcp", "mysql": "3306/tcp"},
         "cache": {"valkey": "6379/tcp", "redis": "6379/tcp"}}
ROLE_ABOUT = {
    "app": "The application itself.",
    "worker": "Background jobs for the application.",
    "database": "The application's own database, on a network with no route out.",
    "cache": "The application's cache, on a network with no route out.",
    "storage": "Where the application's files are stored.",
    "vpn": "A VPN client. The application shares its network, so its internet traffic leaves through the VPN or not at all.",
}


def load(path: Path) -> dict:
    return (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}


def role(key: str, spec: dict) -> str:
    image = spec.get("image", "").lower()
    command = " ".join(map(str, [spec.get("entrypoint", ""), spec.get("command", "")])).lower()
    if re.search(r"postgres|mariadb|mysql|mongo", image):
        return "database"
    if re.search(r"valkey|redis|memcached|keydb", image):
        return "cache"
    if key != "app" and re.search(r"cron|worker|queue|job", key + " " + command):
        return "worker"
    return key if key in ROLE_ABOUT else "app"


def short_image(image: str) -> str:
    name = image.split("@")[0]
    name = re.sub(r":([0-9a-f]{7})[0-9a-f]{33}$", r":\1", name)  # a tag that is a commit
    repo, _, tag = name.rpartition(":") if ":" in name.split("/")[-1] else (name, "", "")
    return f"{repo.split('/')[-1]}:{tag}" if tag else repo.split("/")[-1]


def port(kind: str, image: str) -> list[str]:
    for word, value in PORTS.get(kind, {}).items():
        if word in image:
            return [f"{value}, inside the application's network"]
    return []


class Model:
    def __init__(self, main: Path, applications: Path):
        self.root, self.applications = main.parent, applications
        self.plays = yaml.safe_load(main.read_text()) or []
        inventory = load(self.root / "inventory.yml")
        self.kinds = {host: kind for group, kind in (("servers", "server"), ("clients", "client"))
                      for host in ((inventory.get(group) or {}).get("hosts") or {})}
        self.settings = load(self.root / "labs" / "common.yml")
        self.domain = self.settings.get("infraflow_domain", "lab.example.com")
        self.items: dict[str, dict] = {}
        self.links: list[dict] = []
        self.machines: list[dict] = []

    def item(self, key: str, name: str, icon: str, about: str, where: str, machine: str | None = None,
             ports: list[str] | None = None, docs: str | None = None, **extra) -> str:
        self.items[key] = {"name": name, "icon": icon, "about": about, "where": where, "machine": machine,
                           "ports": ports or [], "docs": DOCS + docs if docs else None, **extra}
        return key

    def link(self, source: str, target: str, kind: str, label: str) -> None:
        self.links.append({"from": source, "to": target, "type": kind, "label": label})

    def build(self) -> dict:
        for key, (name, icon, note, about, docs) in OUTSIDE.items():
            self.item(key, name, icon, about, "Internet, Outbound Only", docs=docs, note=note)
        labs = {play["hosts"]: self.lab(play) for play in self.plays}
        servers = [name for name in labs if self.kinds.get(name) == "server"]
        for name in servers:
            self.server(name, labs[name])
        for name, lab in labs.items():
            if self.kinds.get(name) == "client":
                self.client(name, lab, servers)
        apps = [self.items[app] for m in self.machines for app in m["apps"]]
        off = sum("off" in app for app in apps)
        on = len(apps) - off
        return {"domain": self.domain, "machines": self.machines, "outside": list(OUTSIDE),
                "public": [self.items[app]["name"] + " on " + m["name"] for m in self.machines for app in m["apps"]
                           if self.items[app].get("public") and "off" not in self.items[app]],
                "items": self.items, "links": self.links, "traffic": TRAFFIC, "logos": LOGOS,
                "summary": f"{len(servers)} server{'s' * (len(servers) != 1)}, "
                           f"{len(labs) - len(servers)} client{'s' * (len(labs) - len(servers) != 1)}, "
                           f"{on} application{'s' * (on != 1)} on, {off} off"}

    def lab(self, play: dict) -> dict:
        """A machine's steps from its play in main.yml, and its settings."""
        settings, platform, applications = {}, [], []
        for path in play.get("vars_files") or []:
            settings.update(load(self.root / path))
        for task in play.get("tasks") or []:
            target = task.get("ansible.builtin.import_tasks") or task.get("import_tasks") or ""
            parts = Path(target).parts
            if parts[:2] == ("services", "platform") and len(parts) > 2:
                platform.append(parts[2])
            elif target == "services/applications/deploy.yml":
                applications.append((task.get("vars") or {})["app"])
        return {"settings": settings, "platform": platform, "applications": applications,
                "file": next((p for p in play.get("vars_files") or [] if p != "labs/common.yml"), "main.yml")}

    def host(self, machine: str, kind: str, lab: dict) -> list[str]:
        parts = []
        role_here = "public" if kind == "server" and lab["settings"].get("firewall_lan_ports") else kind
        for service in lab["platform"]:
            if service not in HOST:
                continue
            name, icon, about, docs = HOST[service]
            extra_about, ports = ABOUT.get((service, role_here), (None, []))
            if service == "ssh":
                name = "SSH Server" if kind == "server" else "SSH Client"
            if service == "desktop":
                about = self.desktop_about(lab)
            parts.append(self.item(f"{machine}:{service}", name, icon, extra_about or about,
                                   "Host (Plain Linux)", machine, ports, docs))
            if service == "system":
                self.link(parts[-1], "repositories", "packages", "Security updates and packages")
            if service == "tailscale":
                self.link(parts[-1], "coordination", "tailscale", "Sign in, keys, peer addresses")
        return parts

    def desktop_about(self, lab: dict) -> str:
        apps = lab["settings"].get("desktop_apps") or {}
        names = {"firefox": "Firefox", "chromium": "Chromium", "thunderbird": "Thunderbird",
                 "vlc": "VLC",
                 "kdeconnect": "KDE Connect", "vscodium": "VSCodium", "flatpak": "Flatpak with Flathub",
                 "dev_tools": "Developer Tools"}
        on = [names.get(key, key) for key, value in apps.items() if value]
        return "The KDE Plasma desktop with " + (", ".join(on) if on else "no extra apps") + "."

    def server(self, name: str, lab: dict) -> None:
        host = self.host(name, "server", lab)
        switches = lab["settings"].get("applications") or {}
        edge, apps = [], []
        for key in lab["applications"]:
            definition = load(self.applications / key / "service.yml")
            compose = yaml.safe_load(JINJA.sub("x", (self.applications / key / "compose.yaml").read_text()))
            if key in ("lego", "nginx"):
                edge.append(self.edge(name, key, definition, compose, host))
            else:
                apps.append(self.application(name, key, definition, compose, switches.get(key, False), lab))
        nginx = f"{name}:nginx"
        if nginx in self.items:
            for app in apps:
                for site in [] if "off" in self.items[app] else self.items[app]["sites"]:
                    target = next(c for c in self.items[app]["containers"]
                                  if site["upstream"].split(":")[0] in self.items[c]["aliases"])
                    self.link(nginx, target, "route", f"https://{site['fqdn']} to {site['upstream']}")
            if f"{name}:lego" in self.items:
                self.link(f"{name}:lego", nginx, "cert", "Writes the certificate nginx serves")
        if f"{name}:docker" in self.items:
            self.link(f"{name}:docker", "registries", "registry", "Pulls pinned images")
        self.machines.append({"id": name, "kind": "server", "name": name,
                              "meta": f"{'Public Server' if any('public' in self.items[app] for app in apps) else 'Server'} · Debian 13",
                              "host": host, "edge": edge, "apps": apps,
                              "docs": DOCS + lab["file"]})

    def edge(self, machine: str, key: str, definition: dict, compose: dict, host: list[str]) -> str:
        image = next(iter((compose.get("services") or {}).values()), {}).get("image", "")
        if key == "nginx":
            return self.item(f"{machine}:nginx", "Entry Point (nginx)", "nginx",
                             definition.get("about", ""), "Docker", machine,
                             ["443/tcp and 80/tcp, on the tailnet address only"],
                             "services/applications/nginx/service.yml", image=short_image(image))
        timer = self.item(f"{machine}:lego-timer", "Renewal Timer", "clock",
                          "A systemd timer on the host. Once a day it starts the lego container, "
                          "which renews the certificate when it is due, then reloads nginx.",
                          "Host (Plain Linux)", machine, docs="services/applications/lego/service.yml")
        host.append(timer)
        item = self.item(f"{machine}:lego", "Certificates (lego)", "lock", definition.get("about", ""),
                         "Docker", machine, ["None: runs for a few seconds, then exits"],
                         "docs/DNS-PROVIDERS.md", image=short_image(image), fqdn=f"*.{self.domain}")
        self.link(timer, item, "internal", "Starts it once a day")
        self.link(item, "letsencrypt", "cert", "Orders and renews the wildcard certificate")
        self.link(item, "dnsprovider", "dns", "Writes the challenge TXT record")
        return item

    def application(self, machine: str, key: str, definition: dict, compose: dict, on: bool, lab: dict) -> str:
        sites = [{"fqdn": f"{site['subdomain']}.{self.domain}", "upstream": site["upstream"]}
                 for site in [definition, *definition.get("more_sites", [])] if "subdomain" in site]
        # An application that is off shows how to switch it on, and no traffic.
        extra = {} if on else {"off": f"applications.{key}: true", "lab": lab["file"]}
        containers = []
        specs = compose.get("services") or {}
        for name, spec in specs.items():
            kind = role(name, spec)
            networks = spec.get("networks") or {}
            aliases = (networks.get("edge") or {}).get("aliases", []) if isinstance(networks, dict) else []
            image = spec.get("image", "")
            ports = port(kind, image)
            for alias, _, number in (site["upstream"].partition(":") for site in sites):
                if alias in aliases:
                    ports = [*ports, f"{number}/tcp, on the edge network for nginx"]
            # Ports it publishes itself: the listen address (x here) or the internet.
            for host_port in spec.get("ports") or []:
                address, _, rest = host_port.partition(":")
                if address != "x":
                    extra["public"] = True
                number = (rest if address == "x" else host_port).split(":")[0]
                protocol = host_port.partition("/")[2] or "tcp"
                ports = [*ports, f"{number}/{protocol}, " + (
                    "on the tailnet address" if address == "x" else "open to the internet")]
            containers.append(self.item(f"{machine}:{key}:{name}", name, kind, ROLE_ABOUT[kind], "Docker", machine,
                                        ports, f"services/applications/{key}/compose.yaml",
                                        image=short_image(image), role=kind,
                                        aliases=aliases))
        for name, spec in specs.items():
            depends = spec.get("depends_on") or []
            for target in (depends if isinstance(depends, list) else depends.keys()):
                if on and target in specs:
                    self.link(f"{machine}:{key}:{name}", f"{machine}:{key}:{target}", "internal", "Depends on")
        public_name = lab["settings"].get(f"{key}_domain")
        if on and extra.get("public"):
            self.link(f"{machine}:{key}", "letsencrypt", "cert", "Gets its own certificate over port 443")
        return self.item(f"{machine}:{key}", definition.get("name", key), key if key in LOGOS else "box",
                         definition.get("about", ""), "Docker", machine,
                         docs=f"services/applications/{key}/service.yml",
                         fqdn=sites[0]["fqdn"] if sites else public_name, sites=sites, containers=containers, **extra)

    def client(self, name: str, lab: dict, servers: list[str]) -> None:
        host = self.host(name, "client", lab)
        machine = self.item(name, name, "laptop", "A client on the tailnet. It opens the lab's applications "
                            "in a browser and reaches the servers over SSH.", "Tailnet Client", name,
                            docs=lab["file"])
        for server in servers:
            if f"{server}:nginx" in self.items:
                self.link(machine, f"{server}:nginx", "tailnet", f"HTTPS to *.{self.domain}")
            if f"{server}:ssh" in self.items:
                self.link(machine, f"{server}:ssh", "tailnet", "SSH over the tailnet")
        self.link(machine, "dnsprovider", "dns", f"Looks up *.{self.domain}")
        self.machines.append({"id": name, "kind": "client", "name": name,
                              "meta": "Client" + (" · KDE Plasma" if "desktop" in lab["platform"] else ""),
                              "host": host, "edge": [], "apps": [], "docs": DOCS + lab["file"]})


def main() -> None:
    main_yml = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "main.yml"
    applications = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "services" / "applications"
    model = Model(main_yml, applications).build()
    data = json.dumps(model, indent=1, sort_keys=True).replace("</", "<\\/")
    sys.stdout.write((HERE / "page.html").read_text().replace("/*MODEL*/null", data))


if __name__ == "__main__":
    main()
