#!/usr/bin/env python3
"""Install the pinned ix Linux port's kernel payload, headers and teaching sources."""
import argparse
from pathlib import Path
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
for arg in ("source", "objects", "uapi", "destination"):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
tree = args.source.resolve()
obj = args.objects.resolve()
headers = args.uapi.resolve() / "include"
root = args.destination.resolve()
port = Path(__file__).resolve().with_name("ix-port")
linux = root / "src/linux"

def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)

copy(obj / "arch/x86/boot/bzImage", root / "boot/linux")
(root / "boot/cmdline").write_text("mac80211_hwsim.radios=0\n")
for folder in ("linux", "asm", "asm-generic", "mtd", "scsi"):
    shutil.copytree(headers / folder, root / "include" / folder, dirs_exist_ok=True)
copy(port / "kernel", root / "bin/kernel")
(root / "bin/kernel").chmod(0o755)
copy(port / "table.c", root / "src/table.c")
for item in ("init/main.c", "lib/ctype.c", "COPYING", "LICENSES/preferred/GPL-2.0",
             "LICENSES/exceptions/Linux-syscall-note"):
    copy(tree / item, linux / item)
for item in (".config", "include/generated/autoconf.h"):
    copy(obj / item, linux / item)

# Kbuild's dependency files also name generated headers in the object tree.
for dep in ("init/.main.o.cmd", "lib/.ctype.o.cmd"):
    for line in (obj / dep).read_text().splitlines():
        fields = line.strip().split()
        if not fields or not fields[0].endswith(".h"):
            continue
        filename = Path(fields[0])
        source = filename if filename.is_absolute() else obj / filename
        if source.is_relative_to(tree):
            relative = source.relative_to(tree)
        else:
            relative = source.relative_to(obj)
        copy(source, linux / relative)

subprocess.run(["objcopy", "-O", "binary", "-j", ".rodata", obj / "lib/ctype.o",
                linux / "ctype"], check=True)
if (linux / "ctype").stat().st_size != 256:
    raise ValueError("Expected the 256-byte ix ctype reference")
