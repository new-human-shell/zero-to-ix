#!/usr/bin/env python3
"""Build the original 0.01 modules as 32-bit i386 objects using GCC 2.7."""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

src, sysroot, out = map(lambda p: Path(p).resolve(), sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
cc = sysroot / "usr/lib/gcc-lib/i486-linux/2.7.2.3"
lib = sysroot / "lib"
runner = ["qemu-i386", str(lib/"ld-linux.so.2"), "--library-path", str(lib)]
def run(*args):
    subprocess.run(args, check=True)

def build(path):
    tag = path.relative_to(src).as_posix().replace("/", "-")
    obj = out / (tag+".o")
    asm = out / (tag+".s")
    if path.suffix == ".c":
        pre = out / (tag+".i")
        run(*runner, cc/"cpp", "-undef", "-D__GNUC__=2", "-Di386", "-nostdinc", "-I"+str(src/"include"), path, pre)
        run(*runner, cc/"cc1", "-quiet", "-O", "-m386", "-fomit-frame-pointer", "-fno-builtin", pre, "-o", asm)
        s = asm.read_text(encoding="latin1")
        # These inline-assembly names used the Minix compiler's leading underline.
        s = re.sub(r"\b_(buf|columns|attr|tty_write|current)\b", r"\1", s)
    else:
        s = path.read_text(encoding="latin1")
        # Original a.out GAS used log2 alignment and leading underscores.
        s = re.sub(r"\b_([a-zA-Z_]\w*)", r"\1", s)
        s = s.replace(".align", ".p2align")
        s = s.replace("xorl %al,%al","xorb %al,%al")
    asm.write_text(s, encoding="latin1")
    run("as", "--32", asm, "-o", obj)
    return obj

sources = [src/"boot/head.s", src/"init/main.c"]
for sub in ("kernel","mm","fs","lib"):
    sources.extend(sorted(p for p in (src/sub).iterdir() if p.suffix in (".c",".s")))
with ThreadPoolExecutor(max_workers=4) as pool:
    objects = list(pool.map(build, sources))
run("ld", "-m", "elf_i386", "-T", Path(__file__).with_name("link.ld"), "-o", out/"system.elf", *objects)
run("objcopy", "-O", "binary", out/"system.elf", out/"system.bin")
kernel = (out/"system.bin").read_bytes()
boot = (src/"boot/boot.s").read_text().replace("|",";")
boot = "SYSSIZE = %d\n" % ((len(kernel)+15)//16) + boot
(out/"boot.s").write_text(boot)
subprocess.run(["as86", "-0", "-o", "boot.o", "boot.s"], cwd=out, check=True)
subprocess.run(["ld86", "-0", "-s", "-o", "boot.minix", "boot.o"], cwd=out, check=True)
sector = (out/"boot.minix").read_bytes()[32:]
assert len(sector) <= 510 and len(kernel) <= 8*65536
image = sector.ljust(510, b'\0') + b'\x55\xaa' + kernel
(out/"os.img").write_bytes(image.ljust(1440*1024,b'\0'))
