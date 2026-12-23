#!/usr/bin/env bash
# Throwaway end-to-end test: deploys main.yml's server-1 play onto THIS machine
# with a test certificate authority and only the applications named as
# arguments switched on (default: nextcloud), checks TLS and each application
# through nginx, then switches them off again. It changes
# the machine (/srv/infraflow, systemd units), so it runs only in CI or when
# INFRAFLOW_THROWAWAY_HOST=1 says the machine may be thrown away.
# Tailscale, SSH hardening and the firewall are left out: they need a real
# tailnet and a real login. It also runs the deploy in check mode (make plan).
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
apps=("$@")
if [[ ${#apps[@]} -eq 0 ]]; then apps=(nextcloud); fi

echo "== Start the test certificate authority"
docker compose -f "$repo/ci/acme-test/compose.yaml" up -d --wait

echo "== Write the test settings and secrets"
# main.yml's server-1 play, run on this machine: the inventory points
# server-1 here, and the settings below win over labs/. Tailscale, SSH
# hardening and the firewall are skipped; the certificate comes from the
# test CA.
cat >"$work/inventory.yml" <<EOF
servers:
  hosts:
    server-1:
      ansible_connection: local
      ansible_python_interpreter: ${TARGET_PYTHON:-/usr/bin/python3}
EOF
cat >"$work/settings.yml" <<EOF
infraflow_secrets_file: $work/secrets.sops.yaml
applications: $(python3 "$repo/ci/applications.py" switches "${apps[@]}")
infraflow_listen_address: 127.0.0.1
system_hostname: ""
system_ntp: false
docker_install: false
hardening_auto_reboot: false
hardening_disabled_services: []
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
DNS_PROVIDER_ENV="EXEC_POLLING_INTERVAL=2" python3 "$repo/scripts/make-secrets.py" --non-interactive --applications "${apps[@]}"

cd "$repo"
deploy=(ansible-playbook main.yml -i "$work/inventory.yml" --limit server-1 -e "@$work/settings.yml"
        --skip-tags "ssh,firewall,tailscale" "${extra[@]}")

echo "== First deploy"
"${deploy[@]}"

echo "== Second deploy changes nothing"
"${deploy[@]}" | tee "$work/second.log"
grep -Eq 'server-1 +: ok=[0-9]+ +changed=0 ' "$work/second.log"

echo "== make plan works and finds nothing to change"
"${deploy[@]}" --check --diff | tee "$work/plan.log"
grep -Eq 'server-1 +: ok=[0-9]+ +changed=0 ' "$work/plan.log"

echo "== HTTPS with the test CA's certificate, HTTP redirects"
curl --noproxy '*' -fsS -k https://127.0.0.1:15000/roots/0 >"$work/root.pem"
get() { # name path: what nginx answers for https://<name>.<domain><path>
  curl --noproxy '*' -fsSL --cacert "$work/root.pem" --resolve "*:443:127.0.0.1" "https://$1.$domain$2"
}
[[ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' --resolve "*:80:127.0.0.1" "http://any.$domain/")" == "301" ]]
if get unknown / >/dev/null 2>&1; then
  echo "nginx answered a name the lab does not serve" >&2
  exit 1
fi

echo "== Every application answers through nginx (check: in its service.yml)"
python3 "$repo/ci/applications.py" checks "${apps[@]}" >"$work/checks"
while IFS=$'\t' read -r app name path expect; do
  answer="$(get "$name" "$path" || true)"
  if [[ "$answer" != *"$expect"* ]]; then
    echo "$app: https://$name.$domain$path does not answer with: $expect" >&2
    exit 1
  fi
  echo "ok: $app"
done <"$work/checks"

if [[ " ${apps[*]} " == *" nextcloud "* ]]; then
  echo "== Nextcloud uses PostgreSQL and Valkey"
  occ=(sudo docker compose --project-directory /srv/infraflow/nextcloud exec -T -u www-data app php occ)
  [[ "$("${occ[@]}" config:system:get dbtype)" == pgsql ]]
  [[ "$("${occ[@]}" config:system:get memcache.locking)" == *Redis* ]]
fi

echo "== The start script stops everything and starts it again in order"
sudo /srv/infraflow/applications.sh start

echo "== Memory in use"
sudo docker stats --no-stream --format '{{.Name}}\t{{.MemUsage}}' | sort

echo "== Lynis audit of the deployed machine"
sudo lynis audit system --quick --no-colors --no-log | grep -E "Hardening index|Warnings" || true

echo "== Switched off: containers, site and secrets go, data stays"
"${deploy[@]}" -e "{\"applications\": $(python3 "$repo/ci/applications.py" switches)}"
for app in "${apps[@]}"; do
  [[ -z "$(sudo docker ps -aq --filter "label=com.docker.compose.project=$app")" ]]
  [[ -d "/srv/infraflow/$app" && ! -e "/srv/infraflow/$app/secrets" ]]
  [[ ! -e "/srv/infraflow/nginx/conf.d/$app.conf" ]]
done

echo "All checks passed."
