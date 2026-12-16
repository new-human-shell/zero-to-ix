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
    make first-book

This makes the small edition with Python, Make, NASM and LuaLaTeX. To use a different LuaLaTeX executable set `LUALATEX`. The lesson sources are in `usr/src/book/lessons/`. Each source listing reads numbered lines directly from its actual snapshot. Set the listing's speaker to A for Jason, B for historical source or C for newly generated code. The default ink for bare TeX is black.

## Boot a PDF

`make book` writes `zero-to-ix.pdf` beside the repository’s Makefile. The small edition and intermediate files live in `usr/obj/book`. The full build also needs the [ix build tools](../ix/BUILD.md) and the installer tools above. Allow about half a GiB for the finished book in addition to the installer and its caches. The PDF includes the live system, the installer, the upstream archives and a copy of the book sources. In a Git checkout it takes your working copies of tracked files and the manuscript and boot sources under `usr/src/book`. Use a clean tree for public copies.

`make boot-book` builds the book and opens the full edition in the current terminal. Use `make book-book-simple` to boot the existing file directly. With just the PDF and QEMU, run this in the directory containing the file.

    qemu-system-x86_64 -cpu max -m 2048 -no-reboot -nographic \
      -drive file=zero-to-ix.pdf,if=virtio,format=raw,readonly=on

Leave the serial entry selected for a live ix shell. The PDF is the only disk. Linux reads the original SquashFS and layers your changes over it in RAM. Try `head -c 8 /zero-to-ix.pdf`, `cat /usr/src/linux/init/main.c` and `sh /book/tinycc.sh`. Type `exit` to quit. The installer entries open the chapter 12 environment. Use `make iso` for ordinary installation media.

`make first-book` builds the web edition without downloading ix. Boot it in a window and look in the upper left corner.

    qemu-system-i386 -snapshot -drive file=usr/obj/book/zero-to-ix-0.0.pdf,format=raw

### The first thirteen bytes

    head -c 13 zero-to-ix.pdf | ndisasm -b 16 -
    qpdf --show-object=trailer zero-to-ix.pdf

[cover.asm](boot/cover.asm) starts with a PDF version line that executes as five instructions in 16-bit mode. The next two bytes jump past the PDF stream declaration. In the small edition NASM includes the actual 0.0 program there. For the full edition [disk.py](tools/disk.py) adds the live menu to a private copy of the last installer and runs its pinned Limine BIOS installer. [bind.py](tools/bind.py) reads the original short jump to find Limine's entry point. It uses only the space ahead of that point for the PDF header. The disk signature stays at bytes 510 and 511.

The trailer's `/IxDisk` reference identifies the uncompressed stream. Its length covers everything from the jump destination through the last byte of the disk image. The typeset pages follow it. Their object numbers stay the same and the binder adjusts the byte offsets in LuaLaTeX's cross-reference table. Saving the PDF through a reader or optimizer can rewrite the first sector. Keep the original to boot.

Install `qpdf` and `poppler-utils` for `make test-book`. It compares both PDFs with the typeset text, checks the disk stream, boots the web edition through the first lesson's VGA and CPU checks, and runs `/book/verify-installed.sh` in the full edition. See `usr/obj/book/boot.log` for the serial transcript and `usr/obj/book/xorriso.log` for the ISO build. Set `ZERO_OBJ` to relocate the intermediate files and small edition and `QEMU64` to choose a different x86-64 emulator.
