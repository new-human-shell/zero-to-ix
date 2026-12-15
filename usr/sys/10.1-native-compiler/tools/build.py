#!/usr/bin/env python3
"""Build the 0.10, 0.11-pre or 0.11 kernel with the Volume I cross compiler."""
import argparse
import os
from pathlib import Path
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

parser = argparse.ArgumentParser(description=__doc__)
for argument in ("source", "sysroot", "output"):
    parser.add_argument(argument, type=Path)
arguments = parser.parse_args()
source = arguments.source.resolve()
sysroot = arguments.sysroot.resolve()
output = arguments.output.resolve()
output.mkdir(parents=True, exist_ok=True)

compiler = sysroot / "usr/lib/gcc-lib/i486-linux/2.7.2.3"
library = sysroot / "lib"
runner = ["qemu-i386", library / "ld-linux.so.2", "--library-path", library]
inline_names = (
    "buf|columns|attr|tty_write|current|table_list|origin|video_num_columns|"
    "scr_end|pos|video_mem_start|last_task_used_math"
)


def run(*args):
    subprocess.run(args, check=True)


def compile_object(path):
    name = path.relative_to(source).as_posix().replace("/", "-")
    obj = output / (name + ".o")
    assembly = output / (name + ".s")
    if path.suffix in (".c", ".S"):
        preprocessed = output / (name + ".i")
        flags = ["-traditional", "-P"] if path.suffix == ".S" else []
        run(*runner, compiler / "cpp", *flags, "-undef", "-D__GNUC__=2", "-Di386",
            "-nostdinc", "-I" + str(source / "include"), path, preprocessed)
    if path.suffix == ".c":
        run(*runner, compiler / "cc1", "-quiet", "-O", "-m386", "-fomit-frame-pointer",
            "-fno-builtin", preprocessed, "-o", assembly)
        text = assembly.read_text(encoding="latin1")
        # Inline assembly was written for an a.out compiler with a leading underscore.
        text = re.sub(r"\b_(" + inline_names + r")\b", r"\1", text)
    else:
        assembly_input = preprocessed if path.suffix == ".S" else path
        text = assembly_input.read_text(encoding="latin1")
        text = re.sub(r"\b_([a-zA-Z_]\w*)", r"\1", text)
        # The period GAS .align operand denoted a power of two.
        text = text.replace(".align", ".p2align")
    text = re.sub(r"xorl\s+%al,%al", "xorb %al,%al", text)
    assembly.write_text(text, encoding="latin1")
    run("as", "--32", assembly, "-o", obj)
    return obj


def module_sources(folder):
    # Match the historical build's object list, including its link order.
    makefile = (folder / "Makefile").read_text().replace("\\\n", " ")
    modules = re.search(r"^OBJS\s*=\s*(.+)$", makefile, re.M)
    if not modules:
        raise ValueError(f"No OBJS definition in {folder}/Makefile")
    for obj in modules.group(1).split():
        for suffix in (".c", ".S", ".s"):
            path = folder / (Path(obj).stem + suffix)
            if path.is_file():
                yield path
                break
        else:
            raise ValueError(f"Missing source for {folder / obj}")


def assemble_16bit(name, kernel_size):
    text = (source / "boot" / (name + ".s")).read_text()
    if name == "bootsect" and not re.search(r"^SYSSIZE\s*=", text, re.M):
        # The 0.10 Makefile prepended the size in 16-byte units.
        text = f"SYSSIZE = {(kernel_size + 15) // 16}\n" + text
    assembly = output / (name + ".as86")
    assembly.write_text(text.replace("!", ";").replace("|", ";"))
    obj = output / (name + ".o")
    executable = output / (name + ".minix")
    subprocess.run(["as86", "-0", "-a", "-o", obj.name, assembly.name], cwd=output, check=True)
    subprocess.run(["ld86", "-0", "-s", "-o", executable.name, obj.name], cwd=output, check=True)
    return executable.read_bytes()[32:]


sources = [source / "boot/head.s", source / "init/main.c"]
for part in ("kernel", "kernel/math", "kernel/blk_drv", "kernel/chr_drv", "mm", "fs", "lib"):
    folder = source / part
    if folder.is_dir():
        sources.extend(module_sources(folder))
with ThreadPoolExecutor(max_workers=4) as pool:
    objects = list(pool.map(compile_object, sources))

system_elf = output / "system.elf"
system_bin = output / "system.bin"
run("ld", "-m", "elf_i386", "-T", Path(__file__).with_name("link.ld"), "-o", system_elf, *objects)
run("objcopy", "-O", "binary", system_elf, system_bin)
system = system_bin.read_bytes()
boot = bytearray(assemble_16bit("bootsect", len(system)))
setup = assemble_16bit("setup", len(system))
if len(boot) != 512 or boot[-2:] != b"\x55\xaa":
    raise ValueError("Boot sector must be 512 bytes with signature 55 aa")
if len(setup) > 4 * 512 or len(system) > 0x30000:
    raise ValueError("Setup or system exceeds the loader's size limit")
root_device = int(os.environ.get("ROOT_DEV", "0x301"), 0)
boot[508:510] = root_device.to_bytes(2, "little")
image = boot + setup.ljust(4 * 512, b"\0") + system
(output / "os.img").write_bytes(image.ljust(1440 * 1024, b"\0"))
