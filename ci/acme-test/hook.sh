#!/bin/sh
# lego "exec" DNS provider for the CI test: puts the DNS-01 record into
# Pebble's test DNS server. Arguments: present|cleanup <fqdn> <value>. The test
# itself uses "address <name> <IPv4>" to point a name at a container.
set -eu
case "$1" in
  present) path=set-txt; body="{\"host\":\"$2\",\"value\":\"$3\"}" ;;
  cleanup) path=clear-txt; body="{\"host\":\"$2\"}" ;;
  address) path=add-a; body="{\"host\":\"$2\",\"addresses\":[\"$3\"]}" ;;
  *) exit 0 ;;
esac
wget -q -O /dev/null --post-data "$body" "http://challtestsrv:8055/$path"
