#!/bin/sh
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
printf '%s\n' apple apricot banana | grep '^a' | wc -l > "$d/result" || exit 1
[ "$(cat "$d/result")" -eq 2 ] || exit 1
/bin/box sh -c 'words=(peach pear); declare -A counts=([pear]=2); [ "${words[1]}" = pear ] && [ "${counts[pear]}" = 2 ]' || exit 1
echo 'box: pipeline 2, indexed and associative arrays OK'
