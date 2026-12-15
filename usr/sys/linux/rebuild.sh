#!/bin/sh
# Rebuild the selected source checkpoint into the requested working directory.
set -eu
if [ "$#" -ne 2 ]; then
    echo "usage: $0 {base|ix|terminal} BUILD-DIRECTORY" >&2
    exit 2
fi
variant=$1
case "$variant" in base|ix|terminal) ;; *) exit 2 ;; esac
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$2"
work=$(realpath "$2")
sha=92e118f37ec9971bb20f91144cc5907fac4af7899f60109681ce2462e0e22eec
if [ -f "$here/reference/linux-7.3.8.tar.xz" ]; then
    default_tarball="$here/reference/linux-7.3.8.tar.xz"
else
    default_tarball="$work/linux-7.3.8.tar.xz"
fi
tarball=${LINUX_TARBALL:-"$default_tarball"}
if [ ! -f "$tarball" ]; then
    curl -fL --retry 3 https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.8.tar.xz -o "$tarball.part"
    mv "$tarball.part" "$tarball"
fi
printf '%s  %s\n' "$sha" "$tarball" | sha256sum -c -
src="$work/source-$variant"
if [ ! -f "$src/.book-source-ready" ]; then
    temp=$(mktemp -d "$work/unpack.XXXXXX")
    tar -xJf "$tarball" --strip-components=1 -C "$temp"
    touch "$temp/.book-source-ready"
    mv "$temp" "$src"
fi
if [ "$variant" = terminal ]; then python3 "$here/kernel/edit.py" "$src"; fi
obj="$work/objects-$variant"
mkdir -p "$obj"
cp "$here/kernel/$variant.config" "$obj/.config"
export KBUILD_BUILD_TIMESTAMP='2026-12-01 00:00:00 UTC'
export KBUILD_BUILD_HOST=ix KBUILD_BUILD_USER=jwnix KBUILD_BUILD_VERSION=1
make -s -C "$src" O="$obj" ARCH=x86_64 olddefconfig
make -C "$src" O="$obj" ARCH=x86_64 -j"${JOBS:-4}" bzImage
mkdir -p "$work/images"
cp "$obj/arch/x86/boot/bzImage" "$work/images/$variant.bzImage"
if [ "$variant" != base ]; then
    make -s -C "$src" O="$obj" ARCH=x86_64 headers_install INSTALL_HDR_PATH="$work/export-$variant"
    python3 "$here/pack-layer.py" "$src" "$obj" "$work/export-$variant" "$work/root-$variant"
fi
sha256sum "$work/images/$variant.bzImage"
