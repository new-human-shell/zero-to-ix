#!/bin/sh
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
printf 'password\n' | wifi-key IEEE visible > "$d/network" || exit 1
grep -q 'ssid=49454545' "$d/network" || exit 1
grep -q 'psk=f42c6fc52df0ebef9ebb4b90b38a5f902e83fe1b135a70e23aed762e9710a12e' "$d/network" || exit 1
if printf 'short\n' | wifi-key IEEE visible > "$d/bad" 2>/dev/null; then exit 1; fi
wpa_cli -v | grep -q '2.12.2' || exit 1
wpa_supplicant -v | grep -q '2.12.2' || exit 1
wpa_supplicant -g "$d/control" -B || exit 1
wpa_cli -g "$d/control" ping | grep -x PONG || exit 1
wpa_cli -g "$d/control" terminate | grep -x OK || exit 1
echo 'wpa: IEEE test key derived, short passphrase refused'
