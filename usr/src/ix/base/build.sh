#!/usr/bin/env bash
# Rebuild static ix userspace from the checksummed source inputs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(realpath -m "${IX_WORK:-$PWD/ix-build}")
store=$(realpath -m "${IX_SOURCES:-$work/downloads}")
ix=$work/ix
host=$work/host-musl
export IX=$ix JOBS=${JOBS:-4}
mkdir -p "$work" "$store"
fetch() { python3 "$here/fetch.py" "$store" "$@"; }
extract() {
  local parent segment
  parent=$(dirname "$2")
  mkdir -p "$parent"
  segment=$(mktemp -d "$parent/.extract.XXXXXX")
  tar -xf "$1" -C "$segment" --strip-components=1 --no-same-owner
  mv "$segment" "$2"
}
prepare() {
  fetch ix
  if [[ ! -d $ix ]]; then extract "$store/ix.tgz" "$ix"; fi
  mkdir -p "$work/layers"
}
tree() {
  local port=$1 file=$2 dir=$ix/src/sys/$1/src/tree
  fetch "$port"
  if [[ ! -d $dir ]]; then extract "$store/$file" "$dir"; fi
}
build_host() {
  # Prefer a native musl toolchain, including on hosts with a wrapped gcc.
  if command -v musl-gcc >/dev/null; then return; fi
  export PATH="$host/bin:$PATH"
  tree musl musl.tgz
  [[ ! -x $host/bin/musl-gcc ]] || return 0
  mkdir -p "$work/host-obj" "$host"
  (cd "$work/host-obj"
   "$ix/src/sys/musl/src/tree/configure" --prefix="$host" --disable-shared --enable-wrapper=gcc
   make -s -j"$JOBS"
   make -s install)
}
stage() {
  local name=$1 dir=$ix/src/sys/$1
  local root=$dir/src/root
  [[ ! -e $work/layers/$name ]] || return 0
  mkdir -p "$dir/src"
  case "$name" in
    toybox) tree toybox toybox.tgz; build_host ;;
    musl) tree musl musl.tgz ;;
    tinycc) stage musl; tree tinycc tcc.tgz; build_host ;;
    cert) fetch cert; mkdir -p "$dir/src/tree"; cp "$store/cert.pem" "$dir/src/tree/.download" ;;
    curl) tree curl curl.txz; build_host
        fetch zlib libre
        cp "$store/zlib.tgz" "$dir/src/zlib-1.3.2.tar.gz"
        cp "$store/libre.tgz" "$dir/src/libressl-4.4.1.tar.gz" ;;
    wpa) tree wpa wpa.tgz; build_host; fetch nl nl-license
        cp "$store/nl.tar.zst" "$dir/src/libnl-tiny-2025.03.19~c0df580a.tar.zst"
        cp "$store/nl-license.txt" "$dir/src/lgpl-2.1.txt" ;;
    git) stage curl; tree git git.txz; build_host; fetch make
        cp "$store/make.tgz" "$dir/src/make-4.4.1.tar.gz" ;;
    *) echo "Unknown ix stage: $name" >&2; exit 2 ;;
  esac
  rm -rf "$dir/src/out"
  mkdir -p "$dir/src/out"
  (cd "$dir"; DESTDIR="$dir/src/out" ./build)
  if [[ $name = toybox ]]; then install -Dm644 "$ix/etc/profile" "$dir/src/out/etc/profile"; fi
  rm -rf "$root"
  mv "$dir/src/out" "$root"
  ln -s "$root" "$work/layers/$name"
}
prepare
if [[ ${1:-} = host ]]; then build_host; exit; fi
if [[ $# = 0 ]]; then set -- toybox musl tinycc cert curl wpa git; fi
for name in "$@"; do stage "$name"; done
