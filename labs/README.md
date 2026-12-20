# Labs

One folder per machine. Open a machine's `lab.yml` to see what it is and
which services it runs.

| Folder | What it is |
| --- | --- |
| [`server-1`](server-1/lab.yml) | The example home server: the whole platform, lego, nginx and Nextcloud |
| [`laptop-1`](laptop-1/lab.yml) | The example client and deployer: KDE Plasma, common apps, Tailscale |
| [`common`](common) | What every lab shares: [`settings.yml`](common/settings.yml), the deploy playbook [`deploy.yml`](common/deploy.yml) and [`inventory.py`](common/inventory.py), which turns these folders into Ansible's inventory |

These are placeholders. Keep your real machines in a private copy of this
repository, or in a folder outside it named by `INFRAFLOW_LABS`
([getting started](../docs/GETTING-STARTED.md#3-describe-your-labs)).
Adding a machine: [adding services and machines](../docs/ADDING-SERVICES.md#add-a-machine).
