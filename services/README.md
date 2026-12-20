# Services

Everything the lab runs is a service, in one of two kinds:

| Folder | Kind | Examples |
| --- | --- | --- |
| [`platform`](platform) | What every server needs before it can run applications. Each one is an Ansible role | [`system`](platform/system), [`tailscale`](platform/tailscale), [`docker`](platform/docker), [`lego`](platform/lego), [`nginx`](platform/nginx) |
| [`applications`](applications) | What people use. Each one is a `service.yml` and a Docker Compose file | [`nextcloud`](applications/nextcloud) |

A lab picks its services in its `lab.yml` ([labs](../labs)). How to add one:
[adding services and machines](../docs/adding-services.md).
