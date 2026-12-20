#!/bin/sh
# lego "exec" DNS provider for the CI test: puts the DNS-01 record into
# Pebble's test DNS server. Arguments: present|cleanup <fqdn> <value>.
set -eu
case "$1" in
  present) path=set-txt; body="{\"host\":\"$2\",\"value\":\"$3\"}" ;;
  cleanup) path=clear-txt; body="{\"host\":\"$2\"}" ;;
  *) exit 0 ;;
esac
wget -q -O /dev/null --post-data "$body" "http://challtestsrv:8055/$path"
