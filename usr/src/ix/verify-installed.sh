#!/bin/sh
set -eu
ports='sys/toybox sys/linux sys/musl sys/tinycc sys/cert sys/curl sys/wpa sys/git sys/codex sys/nix sys/qemu sys/xp'
test "$(tr '\n' ' ' </etc/ix-ports)" = "$ports "
test -n "$(uname -r)"
for pkg in toybox musl tinycc cert curl wpa git codex nix qemu xp; do
    echo "checking $pkg"
    sh "/book/$pkg.sh"
done
if test -f /usr/src/SHA256SUMS; then sh /book/sources.sh; fi
echo IX-INSTALLED-SUITE-OK
