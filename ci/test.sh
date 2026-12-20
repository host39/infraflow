#!/usr/bin/env bash
# Throwaway end-to-end test: deploys the whole stack onto THIS machine with a
# test certificate authority, then checks TLS and Nextcloud. It changes
# the machine (/srv/infraflow, systemd units), so it runs only in CI or when
# INFRAFLOW_THROWAWAY_HOST=1 says the machine may be thrown away.
# Tailscale, SSH hardening and the firewall are left out: they need a real
# tailnet and a real login.
set -euo pipefail

if [[ "${CI:-}" != "true" && "${INFRAFLOW_THROWAWAY_HOST:-}" != "1" ]]; then
  echo "Refusing to run: set INFRAFLOW_THROWAWAY_HOST=1 on a machine you can throw away." >&2
  exit 1
fi

repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
read -r -a extra <<<"${INFRAFLOW_TEST_ARGS:-}"
export INFRAFLOW_HOME="$work"
export SOPS_AGE_KEY_FILE="$work/age.key"
domain=lab.example.com
fqdn="cloud.$domain"

echo "== Start the test certificate authority"
docker compose -f "$repo/ci/acme-test/compose.yaml" up -d --wait

echo "== Write a test lab and secrets"
# A labs folder of its own: one server on this machine, without Tailscale,
# SSH hardening and the firewall, getting its certificate from the test CA.
export INFRAFLOW_LABS="$work/labs"
mkdir -p "$INFRAFLOW_LABS/common" "$INFRAFLOW_LABS/server-1"
cat >"$INFRAFLOW_LABS/common/settings.yml" <<EOF
infraflow_domain: $domain
infraflow_secrets_file: $work/secrets.sops.yaml
infraflow_root: /srv/infraflow
infraflow_edge_network: infraflow-edge
infraflow_edge_subnet: 172.30.39.0/24
lego_email: admin@example.com
lego_dns_resolvers: "1.1.1.1:53,9.9.9.9:53"
lego_acme_server: https://pebble:14000/dir
lego_dns_provider: exec
lego_networks: [acme-test]
lego_extra_env:
  EXEC_PATH: /hooks/hook.sh
  LEGO_TLS_SKIP_VERIFY: "true"
  LEGO_DNS_PROPAGATION_WAIT: 2s
lego_extra_volumes:
  - $repo/ci/acme-test/hook.sh:/hooks/hook.sh:ro
EOF
cat >"$INFRAFLOW_LABS/server-1/lab.yml" <<EOF
kind: server
services:
  platform: [system, docker]
  applications: [lego, nginx, nextcloud]
settings:
  ansible_connection: local
  ansible_python_interpreter: ${TARGET_PYTHON:-/usr/bin/python3}
  infraflow_listen_address: 127.0.0.1
  system_hostname: ""
  system_ntp: false
  docker_install: false
EOF
DNS_PROVIDER_ENV="EXEC_POLLING_INTERVAL=2" python3 "$repo/scripts/make-secrets.py" --non-interactive

echo "== First deploy"
cd "$repo"
ansible-playbook -i labs/common/inventory.py labs/common/deploy.yml "${extra[@]}"

echo "== Second deploy changes nothing"
ansible-playbook -i labs/common/inventory.py labs/common/deploy.yml "${extra[@]}" | tee "$work/second.log"
grep -Eq 'server-1 +: ok=[0-9]+ +changed=0 ' "$work/second.log"

echo "== HTTPS with the test CA's certificate, HTTP redirects"
curl --noproxy '*' -fsS -k https://127.0.0.1:15000/roots/0 >"$work/root.pem"
https=(curl --noproxy '*' -fsS --cacert "$work/root.pem" --resolve "$fqdn:443:127.0.0.1")
"${https[@]}" "https://$fqdn/status.php" | grep -q '"installed":true'
"${https[@]}" --tlsv1.3 -o /dev/null "https://$fqdn/status.php"
[[ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' --resolve "$fqdn:80:127.0.0.1" "http://$fqdn/")" == "301" ]]
if curl --noproxy '*' -s --cacert "$work/root.pem" --resolve "unknown.$domain:443:127.0.0.1" "https://unknown.$domain/" >/dev/null; then
  echo "nginx answered a name the lab does not serve" >&2
  exit 1
fi

echo "== Nextcloud uses PostgreSQL and Valkey"
occ=(sudo docker compose --project-directory /srv/infraflow/nextcloud exec -T -u www-data app php occ)
"${occ[@]}" config:system:get dbtype | grep -qx pgsql
"${occ[@]}" config:system:get memcache.locking | grep -q Redis

echo "All checks passed."
