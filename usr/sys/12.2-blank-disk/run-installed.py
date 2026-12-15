#!/usr/bin/env python3
"""Boot a saved ix disk with persistent writes, serial login and QEMU user networking."""

import argparse
import os
from pathlib import Path
import shutil

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("disk", type=Path)
p.add_argument("--qemu", default=os.environ.get("QEMU_X86_64", "qemu-system-x86_64"))
p.add_argument("--ram", type=int, default=1024)
p.add_argument(
    "--uefi",
    type=Path,
    metavar="OVMF_DIR",
    help="boot UEFI using writable firmware settings beside the disk",
)
a = p.parse_args()
disk = a.disk.resolve(strict=True)
if not disk.is_file():
    p.error("select a regular QEMU disk image")
args = [
    a.qemu,
    "-machine",
    "pc,accel=tcg",
    "-cpu",
    "max",
    "-m",
    str(a.ram),
    "-nic",
    "user,model=virtio-net-pci",
    "-display",
    "none",
    "-serial",
    "mon:stdio",
    "-boot",
    "order=c",
    "-drive",
    "if=virtio,file="+str(disk).replace(",",",,")+",format=raw",
]
if a.uefi:
    settings = disk.with_suffix(".vars.fd")
    if not settings.exists():
        shutil.copyfile(a.uefi / "OVMF_VARS_4M.fd", settings)
    args.extend(
        [
            "-drive",
            "if=pflash,unit=0,format=raw,readonly=on,file="+str(a.uefi/"OVMF_CODE_4M.fd").replace(",",",,"),
            "-drive",
            "if=pflash,unit=1,format=raw,file="+str(settings).replace(",",",,"),
        ]
    )
os.execvp(a.qemu, args)
