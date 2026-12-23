#!/bin/bash
# Makes keys once, starts the WireGuard server on UDP port 51820 with masquerading
# to the internet, and writes the client's configuration to /config/client.conf.
set -euo pipefail
umask 077
[[ -s /config/server.key ]] || wg genkey >/config/server.key
[[ -s /config/client.key ]] || wg genkey >/config/client.key
server_key="$(</config/server.key)" client_key="$(</config/client.key)"
cat >/tmp/vpntest.conf <<EOF
[Interface]
Address = 198.51.100.1/24
ListenPort = 51820
PrivateKey = $server_key
PostUp = iptables -I FORWARD -i %i -j ACCEPT; iptables -I FORWARD -o %i -j ACCEPT; iptables -t nat -I POSTROUTING -s 198.51.100.0/24 ! -o %i -j MASQUERADE
PostDown = iptables -D FORWARD -i %i -j ACCEPT; iptables -D FORWARD -o %i -j ACCEPT; iptables -t nat -D POSTROUTING -s 198.51.100.0/24 ! -o %i -j MASQUERADE
[Peer]
PublicKey = $(wg pubkey <<<"$client_key")
AllowedIPs = 198.51.100.2/32
EOF
wg-quick up /tmp/vpntest.conf
trap 'wg-quick down /tmp/vpntest.conf' EXIT
cat >/config/client.conf <<EOF
[Interface]
Address = 198.51.100.2/32
PrivateKey = $client_key
DNS = 1.1.1.1
[Peer]
PublicKey = $(wg pubkey <<<"$server_key")
Endpoint = $ENDPOINT:51820
AllowedIPs = 0.0.0.0/0
EOF
trap 'exit 0' TERM INT
sleep infinity &
wait
