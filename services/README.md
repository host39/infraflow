# Services

Everything the lab runs is a service, in one of two kinds:

| Folder | Kind | Examples |
| --- | --- | --- |
| [`platform`](platform) | What runs on the host itself, before any container. Each one is an Ansible role | [`system`](platform/system), [`ssh`](platform/ssh), [`firewall`](platform/firewall), [`tailscale`](platform/tailscale), [`docker`](platform/docker), [`desktop`](platform/desktop) |
| [`applications`](applications) | What runs in Docker. Each one is a `service.yml` and a Docker Compose file | [`lego`](applications/lego), [`nginx`](applications/nginx), [`nextcloud`](applications/nextcloud) |

A lab picks its services in its `lab.yml` ([labs](../labs)). How to add one:
[adding services and machines](../docs/ADDING-SERVICES.md).
