#!/bin/sh
set -eu
test "$(wc -l < /usr/src/SHA256SUMS)" -eq 12
box sha256sum -c /usr/src/SHA256SUMS
test -s /usr/sys/linux/init/main.c
test -f /usr/src/ix/logos
tree=$(source-tree xp)
test -s "$tree/bin/xp-minimal"
echo 'IX-SOURCES-OK'
