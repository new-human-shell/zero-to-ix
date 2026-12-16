# Building the book and its machines

From the repository root, run `make list` to see the available numbered machines. `make` boots the last one in your checkout. `make 0.0` boots the original letter and `make test AT=0.0` verifies it. A chapter number names its entrance. `make 2` and `make 2.0` start identical guests. `make 2.1 ACTION=image` builds the section without opening a window.

To read a change, run `make diff AT=2.1`, or pass the paths from two `make where` commands to ordinary `diff -ru`. Edit the snapshot under `usr/sys` and issue the same make command to rebuild it. The wrapper copies the selected snapshot into `usr/obj/VERSION/work` and builds there. It discards that copy when the source changes. `make clean AT=2.1` discards only that version's products.

The repository's teaching history is linear. Each checkpoint's commit subject and lightweight tag begin with the printed number. From a clean checkout, `make test-all JOBS=2` checks out every numbered commit independently, runs its original default test, and saves outputs under `usr/obj/replay`. Each .0 checkout repeats its preceding machine. New source lives in a new directory and is directly comparable with earlier versions even without Git. `git switch --detach 5.1` also restores the manuscript as of that section.

## Host tools

Use an x86-64 GNU/Linux host with Python 3.11 or later. On Debian-family hosts these packages cover the build and emulator. Source and build caches can be kept between runs. The final disk test needs free space for a temporary installed system, in addition to the source and media caches. Allow 16 GiB for a full replay, more if you unpack all the modern package sources or keep several installed disks.

    sudo apt install build-essential gcc binutils make git python3 nasm bin86 qemu-system-x86 \
      qemu-utils qemu-user ovmf genisoimage curl ca-certificates cpio xz-utils zstd gzip \
      bzip2 dpkg-dev patch pkg-config rsync mtools xorriso squashfs-tools busybox-static \
      fdisk util-linux dosfstools e2fsprogs mawk dash mount coreutils findutils tar

On NixOS the installer checkpoints use `nix-build` with `<nixpkgs>` to supply the media tools, static BusyBox, musl compiler and UEFI firmware. See [installer.nix](tools/installer.nix). You still need the usual build tools, Python, NASM and QEMU on your path. An installed `musl-gcc` takes precedence. Set `IX_HOST_TOOLS` to use your own installer tool prefix instead, and `OVMF` to select firmware for disk tests.

The 1991 checkpoints fetch checksum-pinned compiler or development-disk inputs on first use. Keep `JWBOOK_CACHE` between runs. TCG works without KVM. The jwnix EFI checkpoint needs a system firmware build with `OVMF_CODE_4M.fd` and `OVMF_VARS_4M.fd` in the same directory. Set `OVMF` to that directory when it differs from `/usr/share/OVMF`.

For the book, install LuaLaTeX plus the font and layout packages. A typical Debian installation is:

    sudo apt install texlive-luatex texlive-latex-extra texlive-fonts-recommended fonts-freefont-ttf fonts-dejavu-core
    make book

The result is `usr/obj/book/Zero-to-ix.pdf`. To use a different LuaLaTeX executable set `LUALATEX`. The lesson sources are in `usr/src/book/lessons/`. Each source listing reads numbered lines directly from its actual snapshot. Set the listing's speaker to A for Jason, B for historical source or C for newly generated code. The default ink for bare TeX is black.
