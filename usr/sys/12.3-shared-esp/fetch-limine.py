#!/usr/bin/env python3
"""Fetch the fixed bootloader release and extract its published source and firmware files."""

import hashlib
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import urllib.request

URL = "https://github.com/Limine-Bootloader/Limine/releases/download/v12.11.3/limine-binary.tar.xz"
SHA256 = "db529e27919dfac716e59992fedc7930271debc86eb584461ebea59c6ad07b7b"
NAMES = (
    "limine.c",
    "limine-bios-hdd.h",
    "limine-bios-cd.bin",
    "limine-bios.sys",
    "limine-uefi-cd.bin",
    "BOOTX64.EFI",
    "LICENSE",
    "3RDPARTY.md",
)
if __name__ == "__main__":
    destination = Path(sys.argv[1])
    destination.mkdir(parents=True, exist_ok=True)
    cached = destination / "limine-binary.tar.xz"
    if not cached.exists():
        with tempfile.NamedTemporaryFile(dir=destination, delete=False) as f:
            partial = Path(f.name)
            try:
                with urllib.request.urlopen(URL, timeout=60) as response:
                    shutil.copyfileobj(response, f)
                f.flush()
                if hashlib.sha256(partial.read_bytes()).hexdigest() != SHA256:
                    raise ValueError("incorrect Limine digest")
                partial.replace(cached)
            finally:
                partial.unlink(missing_ok=True)
    if hashlib.sha256(cached.read_bytes()).hexdigest() != SHA256:
        raise ValueError("incorrect Limine digest")
    with tarfile.open(cached) as archive:
        for name in NAMES:
            matches = [
                m for m in archive if m.name.rsplit("/", 1)[-1] == name and m.isfile()
            ]
            if len(matches) != 1:
                raise ValueError(f"unexpected archive layout for {name}")
            (destination / name).write_bytes(archive.extractfile(matches[0]).read())

    print(destination.resolve())
