#!/bin/sh
set -eu
nix --version | grep -F '2.36.0'
answer=$(nix eval --offline --expr "builtins.foldl' (sum: n: sum + n) 0 [ 8 13 21 ]")
test "$answer" = 42
scratch=$(mktemp -d /tmp/ix-nix.XXXXXX)
printf '%s\n' 'guest store round trip' > "$scratch/receipt"
path=$(nix-store --add "$scratch/receipt")
case "$path" in /nix/store/*-receipt) ;; *) exit 1;; esac
cmp "$scratch/receipt" "$path"
nix-store --verify-path "$path"
printf 'NIX-EVAL=%s NIX-STORE=%s\n' "$answer" "$path"
