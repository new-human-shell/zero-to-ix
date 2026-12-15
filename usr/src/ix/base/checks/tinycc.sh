#!/bin/sh
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
cc /src/80.c -o "$d/width" || exit 1
"$d/width" | grep '78 columns + LF + NUL = 80 bytes' || exit 1
cc /src/vla-test.c -o "$d/arrays" || exit 1
"$d/arrays" | grep 'VLA test passed' || exit 1
echo 'tcc: compiled and ran two ix programs'
