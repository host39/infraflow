#!/usr/bin/env bash
# Throwaway end-to-end test: deploys main.yml's server-1 play onto THIS machine
# with a test certificate authority and only the applications named as
# arguments switched on (default: nextcloud), checks TLS and each application
# through nginx, then switches them off again. The application headscale is
# tested alone, with cloud-1's play. It changes the machine (/srv/infraflow,
# systemd units), so it runs only in CI or when INFRAFLOW_THROWAWAY_HOST=1 says
# the machine may be thrown away.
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
# Tested behind Authelia's sign-in instead of openly.
protected=""
if [[ " ${apps[*]} " == *" authelia "* ]]; then protected=gitea; fi
machine=server-1
if [[ "${apps[*]}" == headscale ]]; then machine=cloud-1; fi

echo "== Start the test certificate authority"
docker compose -f "$repo/ci/acme-test/compose.yaml" up -d --wait

echo "== Write the test settings and secrets"
# main.yml's play of $machine, run on this machine: the inventory points
# that name here, and the settings below win over labs/. Tailscale, SSH
# hardening and the firewall are skipped; the certificate comes from the
# test CA.
cat >"$work/inventory.yml" <<EOF
servers:
  hosts:
    $machine:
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
headscale_acme_server: https://pebble:14000/dir
authelia_protects: [$protected]
lego_acme_server: https://pebble:14000/dir
lego_dns_provider: exec
lego_networks: [acme-test]
lego_extra_env:
  EXEC_PATH: /hooks/hook.sh
  LEGO_TLS_SKIP_VERIFY: "true"
  LEGO_DNS_PROPAGATION_WAIT: 2s
  EXEC_SEQUENCE_INTERVAL: "2"
lego_extra_volumes:
  - $repo/ci/acme-test/hook.sh:/hooks/hook.sh:ro
EOF
if [[ " ${apps[*]} " == *" jellyfin "* ]]; then
  export VPN_TEST_DIR="$work/vpn"
  mkdir "$VPN_TEST_DIR"
  docker compose -f "$repo/ci/vpn-test/compose.yaml" up -d --wait
  sudo install -m 600 -o "$(id -u)" "$VPN_TEST_DIR/client.conf" "$work/vpn.conf"
  export JELLYFIN_VPN_CONFIG="$work/vpn.conf"
fi
if [[ "$machine" == cloud-1 ]]; then
  # Headscale must reach the test CA and trust it, besides the usual ones.
  pebble="$(docker compose -f "$repo/ci/acme-test/compose.yaml" ps -q pebble)"
  docker cp "$pebble:/test/certs/pebble.minica.pem" "$work/pebble.pem"
  sudo install -d /srv/infraflow/headscale
  cat /etc/ssl/certs/ca-certificates.crt "$work/pebble.pem" | sudo tee /srv/infraflow/headscale/test-ca.pem >/dev/null
  sudo tee /srv/infraflow/headscale/compose.override.yaml >/dev/null <<EOF
services:
  app:
    # CI's machine already uses port 443 on another of its addresses.
    ports: !override ["127.0.0.1:443:8443"]
    environment: {SSL_CERT_FILE: /test-ca.pem}
    volumes: ["./test-ca.pem:/test-ca.pem:ro"]
    networks: [default, acme-test]
networks:
  acme-test: {external: true}
EOF
fi
DNS_PROVIDER_ENV="EXEC_POLLING_INTERVAL=2" python3 "$repo/scripts/make-secrets.py" --non-interactive --applications "${apps[@]}"

cd "$repo"
deploy=(ansible-playbook main.yml -i "$work/inventory.yml" --limit "$machine" -e "@$work/settings.yml"
        --skip-tags "ssh,firewall,tailscale" "${extra[@]}")

echo "== First deploy"
"${deploy[@]}"

echo "== Second deploy changes nothing"
"${deploy[@]}" | tee "$work/second.log"
grep -Eq "$machine +: ok=[0-9]+ +changed=0 " "$work/second.log"

echo "== make plan works and finds nothing to change"
"${deploy[@]}" --check --diff | tee "$work/plan.log"
grep -Eq "$machine +: ok=[0-9]+ +changed=0 " "$work/plan.log"

curl --noproxy '*' -fsS -k https://127.0.0.1:15000/roots/0 >"$work/root.pem"
get() { # name path: what nginx answers for https://<name>.<domain><path>
  curl --noproxy '*' -fsSL --cacert "$work/root.pem" --resolve "*:443:127.0.0.1" "https://$1.$domain$2"
}
if [[ "$machine" == server-1 ]]; then
  echo "== HTTPS with the test CA's certificate, HTTP redirects"
  [[ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' --resolve "*:80:127.0.0.1" "http://any.$domain/")" == "301" ]]
  if get unknown / >/dev/null 2>&1; then
    echo "nginx answered a name the lab does not serve" >&2
    exit 1
  fi
fi

echo "== Every application answers through nginx (check: in its service.yml)"
python3 "$repo/ci/applications.py" checks "${apps[@]}" >"$work/checks"
while IFS=$'\t' read -r app name path expect; do
  if [[ "$app" == "$protected" ]]; then
    target="$(curl --noproxy '*' -sS -o /dev/null -w '%{redirect_url}' --cacert "$work/root.pem" \
      --resolve "*:443:127.0.0.1" "https://$name.$domain$path")"
    [[ "$target" == "https://auth.$domain/"* ]]
    echo "ok: $app sends visitors to Authelia first"
    continue
  fi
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

if [[ " ${apps[*]} " == *" jellyfin "* ]]; then
  echo "== Jellyfin reaches the internet through the VPN and only through it"
  jellyfin=(sudo docker compose --project-directory /srv/infraflow/jellyfin exec -T app)
  "${jellyfin[@]}" curl -fsS -m 20 -o /dev/null https://www.cloudflare.com/
  docker compose -f "$repo/ci/vpn-test/compose.yaml" stop
  if "${jellyfin[@]}" curl -fsS -m 10 -o /dev/null https://www.cloudflare.com/; then
    echo "Jellyfin reached the internet without the VPN" >&2
    exit 1
  fi
  [[ "$(get videos /health)" == Healthy ]]
  docker compose -f "$repo/ci/vpn-test/compose.yaml" up -d --wait
fi

if [[ " ${apps[*]} " == *" homeassistant "* && " ${apps[*]} " == *" influxdb "* ]]; then
  echo "== Home Assistant's history arrives in InfluxDB"
  # shellcheck disable=SC2016 # expanded in the container
  query='influx query --org home --token "$(cat /run/secrets/admin_token)" --raw \
    "from(bucket: \"homeassistant\") |> range(start: -1h) |> limit(n: 1)"'
  for _ in {1..30}; do
    rows="$(sudo docker compose --project-directory /srv/infraflow/influxdb exec -T app sh -c "$query" || true)"
    [[ "$rows" != *entity_id* ]] || break
    sleep 5
  done
  [[ "$rows" == *entity_id* ]]
fi

if [[ " ${apps[*]} " == *" ente "* ]]; then
  echo "== Ente's containers reach its storage at the address browsers use"
  storage="$(sudo docker compose --project-directory /srv/infraflow/ente exec -T web \
    curl -fsSk "https://ente-storage.$domain/health")"
  [[ "$storage" == OK ]]
fi

if [[ " ${apps[*]} " == *" samba "* ]]; then
  echo "== Samba: a private folder for each person, and a shared one"
  smb() { # person share command
    # shellcheck disable=SC2016 # expanded in the container
    sudo docker compose --project-directory /srv/infraflow/samba exec -T app sh -c \
      'smbclient "//127.0.0.1/$2" "$(cat "/run/secrets/$1")" -m SMB3 -U "$1" -c "$3"' sh "$@"
  }
  smb john john "put /etc/hostname mine"
  smb john shared "put /etc/hostname ours"
  smb jane shared "get ours /dev/null"
  if smb jane john "ls"; then
    echo "jane can open john's folder" >&2
    exit 1
  fi
fi

if [[ "$machine" == cloud-1 ]]; then
  echo "== Headscale gets its certificate, and a Tailscale client joins it"
  address="$(sudo docker inspect -f '{{(index .NetworkSettings.Networks "acme-test").IPAddress}}' headscale-app-1)"
  docker run --rm --network acme-test --entrypoint /hook.sh -v "$repo/ci/acme-test/hook.sh:/hook.sh:ro" \
    "$(sed -n 's/^ *image: *\(goacme.*\)/\1/p' services/applications/lego/compose.yaml)" address headscale.example.com "$address"
  health="$(curl --noproxy '*' -fsS --retry 5 --retry-all-errors --cacert "$work/root.pem" \
    --resolve "*:443:127.0.0.1" https://headscale.example.com/health)"
  [[ "$health" == *pass* ]]
  headscale=(sudo docker compose --project-directory /srv/infraflow/headscale exec -T app /ko-app/headscale)
  "${headscale[@]}" users create john
  key="$("${headscale[@]}" preauthkeys create --user 1)"
  export TAILNET_TEST_CA="$work/root.pem"
  docker compose -f "$repo/ci/tailnet-test/compose.yaml" up -d
  docker compose -f "$repo/ci/tailnet-test/compose.yaml" exec -T client tailscale --socket=/tmp/tailscaled.sock \
    up --auth-key="$key" --hostname=laptop-1 --login-server=https://headscale.example.com --timeout=60s
  "${headscale[@]}" nodes list | grep laptop-1
  docker compose -f "$repo/ci/tailnet-test/compose.yaml" down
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
