#!/usr/bin/env python3
"""Build the independent installer initramfs and the hybrid ix installation CD."""

import argparse
import gzip
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def binary(name, prefix):
    for directory in ("usr/bin", "usr/sbin", "bin", "sbin"):
        path = prefix / directory / name
        if path.is_file():
            return path.resolve()
    found = shutil.which(name)
    if not found:
        raise SystemExit(f"Missing {name} in the selected host tool prefix and PATH")
    return Path(found)


def initramfs(path, root):
    with (
        path.open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as gz,
    ):

        def member(name, ino, mode, data):
            name = os.fsencode(name) + b"\0"
            fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name), 0]
            hdr = b"070701" + "".join(f"{v:08x}" for v in fields).encode() + name
            gz.write(hdr + bytes(-len(hdr) % 4))
            gz.write(data + bytes(-len(data) % 4))

        for ino, file in enumerate(sorted(root.rglob("*")), 1):
            mode = file.lstat().st_mode
            if file.is_symlink():
                data = os.fsencode(os.readlink(file))
            elif file.is_file():
                data = file.read_bytes()
            else:
                data = b""
            member(str(file.relative_to(root)), ino, mode, data)
        member("TRAILER!!!", 0, 0, b"")


def build_initrd(out, prefix, env, live_only=False):
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root = Path(temp)
        for sub in (
            "bin",
            "lib",
            "dev",
            "proc",
            "sys",
            "cd",
            "payload",
            "tmp",
            "etc",
            "esp",
        ):
            (root / sub).mkdir()
        busy = binary("busybox", prefix)
        # The initramfs starts before a root filesystem exists. Use Debian's static variant.
        if (
            subprocess.run(
                ["readelf", "-l", busy], stdout=subprocess.PIPE, check=True
            ).stdout.find(b"INTERP")
            >= 0
        ):
            raise SystemExit("installer environment requires busybox-static")
        shutil.copy2(busy, root / "bin/busybox")
        for name in subprocess.check_output([busy, "--list"], text=True).splitlines():
            if name not in ("busybox", "[", "[[") and "/" not in name:
                (root / "bin" / name).symlink_to("busybox")
        # Include the test applets with bracket names too.
        for name in ("[", "[["):
            (root / "bin" / name).symlink_to("busybox")
        executables = "dash flock sfdisk wipefs mkfs.fat mke2fs blkid unshare mount umount find mawk stat realpath tar mv od dd cp losetup".split()
        if live_only:
            executables = ["dash", "mount", "losetup", "mawk"]
        for name in executables:
            exe = binary(name, prefix)
            dest = root / "bin" / {"mawk": "awk", "dash": "sh"}.get(name, name)
            dest.unlink(missing_ok=True)
            shutil.copy2(exe, dest)
            linked = subprocess.check_output(["ldd", exe], env=env, text=True)
            if "not found" in linked:
                raise SystemExit(f"Missing library for {exe}:\n{linked}")
            for line in linked.splitlines():
                m = re.search(r"(?:=>\s*)?(/[^ ]+)\s+\(", line)
                if not m:
                    continue
                path = Path(m[1])
                soname = path.name
                if path.is_relative_to("/nix/store"):
                    # Preserve absolute RPATHs and the interpreter name before ldd's "=>".
                    requested = Path(line.split()[0])
                    target = root / (requested if requested.is_absolute() else path).relative_to("/")
                elif "ld-linux" in soname:
                    target = root / "lib64" / soname
                else:
                    target = root / "lib" / soname
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    shutil.copy2(path, target)
        config = prefix / "etc/mke2fs.conf"
        shutil.copy2(
            config if config.exists() else "/etc/mke2fs.conf", root / "etc/mke2fs.conf"
        )
        (root / "etc/passwd").write_text("root:x:0:0:root:/root:/bin/sh\n")
        (root / "etc/group").write_text("root:x:0:\n")
        # Carry the distribution's copyright notices with its installer executables.
        licenses = root / "usr/share/doc/zero-to-ix-installer"
        licenses.mkdir(parents=True)
        for pkg in (
            "busybox-static",
            "coreutils",
            "dash",
            "dosfstools",
            "e2fsprogs",
            "fdisk",
            "findutils",
            "libc6",
            "mawk",
            "mount",
            "tar",
            "util-linux",
        ):
            suffix = Path("usr/share/doc") / pkg / "copyright"
            source = prefix / suffix
            if not source.exists():
                source = Path("/") / suffix
            if source.exists():
                shutil.copy2(source, licenses / (pkg + ".copyright"))
        shutil.copy2(HERE / "init", root / "init")
        if live_only:
            initramfs(out / "installer.gz", root)
            return
        shutil.copy2(HERE / "ix-install", root / "bin/ix-install")
        shutil.copy2(HERE / "systemd-bootx64.efi", root / "lib/systemd-bootx64.efi")
        shutil.copy2(HERE / "systemd-boot.copyright", licenses / "systemd-boot.copyright")
        shutil.copy2(HERE / "ix-start", root / "lib/ix-start")
        initramfs(out / "installer.gz", root)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for option in ("root", "kernel", "limine", "out"):
        p.add_argument("--" + option, type=Path, required=True)
    p.add_argument(
        "--host-tools",
        type=Path,
        default=Path("/"),
        help="optional extracted Debian userspace tools",
    )
    p.add_argument(
        "--live-only",
        action="store_true",
        help="build the observation checkpoint without a disk installer",
    )
    p.add_argument(
        "--payload",
        type=Path,
        help="reuse a previously built SquashFS of this same staged tree",
    )
    a = p.parse_args()
    stage = a.root.resolve()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    kernel = a.kernel.resolve()
    limine = a.limine.resolve()
    prefix = a.host_tools.resolve()
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    if prefix != Path("/"):
        env["LD_LIBRARY_PATH"] = str(prefix / "usr/lib/x86_64-linux-gnu")
    build_initrd(out, prefix, env, a.live_only)
    image = out / "system.sfs" if not a.payload else a.payload.resolve()
    if not a.payload:
        subprocess.run(
            [
                binary("mksquashfs", prefix),
                stage,
                image,
                "-noappend",
                "-all-root",
                "-comp",
                "zstd",
                "-Xcompression-level",
                "8",
                "-processors",
                "2",
                "-no-progress",
                "-no-xattrs",
            ],
            env=env,
            check=True,
        )
    with tempfile.TemporaryDirectory(dir=out) as temp:
        iso = Path(temp)
        for name in (
            "limine-bios-cd.bin",
            "limine-bios.sys",
            "limine-uefi-cd.bin",
            "LICENSE",
            "3RDPARTY.md",
        ):
            shutil.copy2(limine / name, iso / name)
        shutil.copy2(HERE / "limine.conf", iso / "limine.conf")
        efi = iso / "EFI/BOOT"
        efi.mkdir(parents=True)
        shutil.copy2(limine / "BOOTX64.EFI", efi / "BOOTX64.EFI")
        shutil.copy2(HERE / "limine.conf", efi / "limine.conf")
        cmd = [
            binary("xorriso", prefix),
            "-as",
            "mkisofs",
            "-R",
            "-J",
            "--modification-date=2026120100000000",
            "--set_all_file_dates", "2026120100000000",
            "-iso-level",
            "3",
            "-V",
            "ZERO_TO_IX",
            "-b",
            "limine-bios-cd.bin",
            "-no-emul-boot",
            "-boot-load-size",
            "4",
            "-boot-info-table",
            "--efi-boot",
            "limine-uefi-cd.bin",
            "-efi-boot-part",
            "--efi-boot-image",
            "--protective-msdos-label",
            "-o",
            out / "ix-install.iso",
            "-graft-points",
            str(iso),
            f"linux={kernel}",
            f"installer.gz={out}/installer.gz",
            f"system.sfs={image}",
        ]
        subprocess.run(cmd, env=env, check=True)
    print(out / "ix-install.iso")


if __name__ == "__main__":
    main()
