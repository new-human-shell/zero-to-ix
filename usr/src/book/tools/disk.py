#!/usr/bin/env python3
"""Give the last installer a live entry and a BIOS boot sector on a private copy."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

from checkpoint import BOOK, ROOT, WORK, catalog, select, snapshot

PDF = ROOT / "zero-to-ix.pdf"
OUT = WORK / "book"
PRINT = OUT / "print" / PDF.name
SMALL = OUT / "zero-to-ix-0.0.pdf"


def source_tree(dest):
    # Worktree contents at versioned paths, never Git metadata, builds or caches.
    # Include new manuscript and boot sources while the author is editing them.
    if (ROOT/".git").exists():
        names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        files = {ROOT/os.fsdecode(name) for name in names.split(b"\0") if name}
        for pattern in ("*.tex", "lessons/*.tex", "tools/*.py", "boot/*"):
            files.update(BOOK.glob(pattern))
        for source in sorted(files - {PDF}):
            if source.is_symlink() or source.is_file():
                target = dest/source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target, follow_symlinks=False)
    else:
        # A source archive has no index. Leave the output tree behind.
        def ignore(directory, names):
            return [name for name in names if name in (".git", "obj", "__pycache__", "mnt")
                    or Path(directory)/name in (WORK, PDF)]
        shutil.copytree(ROOT, dest, symlinks=True, ignore=ignore)


def build(disk):
    table = catalog()
    version = select(table, "latest")
    installer = snapshot(table[version])
    obj = WORK / version
    sys.path.insert(0, str(installer))
    from media import binary, initramfs

    tmp = disk.parent
    prefix = Path(os.getenv("IX_HOST_TOOLS", obj/"installer-tools"))
    limine = Path(os.getenv("IX_MEDIA_CACHE", WORK/"ix-media")) / "limine"
    subprocess.run([*shlex.split(os.getenv("CC", "cc")), limine/"limine.c", "-o", tmp/"limine"], check=True)

    # Linux unpacks both modules into the same initramfs. Keep the original
    # installer and menu entries intact, selectable below the RAM boots.
    extra = tmp/"extra"
    extra.mkdir()
    shutil.copy2(BOOK/"boot/live", extra/"live")
    initramfs(tmp/"live.gz", extra)
    settings, slash, entries = (installer/"limine.conf").read_text().partition("/")
    menu = tmp/"limine.conf"
    menu.write_text(settings + (BOOK/"boot/limine.conf").read_text() + slash + entries)

    source_tree(tmp/"source")
    log = OUT / "xorriso.log"
    with log.open("wb") as diagnostics:
        result = subprocess.run([
            binary("xorriso", prefix), "-indev", obj/"ix.iso", "-outdev", disk,
            "-map", tmp/"live.gz", "/live.gz",
            "-map", menu, "/limine.conf", "-map", menu, "/EFI/BOOT/limine.conf",
            "-map", tmp/"source", "/pages/usr/src/zero-to-ix",
            "-boot_image", "any", "replay", "-end",
        ], stderr=diagnostics)
    if result.returncode:
        raise SystemExit(log.read_text(errors="replace"))
    subprocess.run([tmp/"limine", "bios-install", "--quiet", disk], check=True)


def command(pdf=PDF):
    return [os.getenv("QEMU64", "qemu-system-x86_64"), "-machine", "pc,accel=tcg",
            "-cpu", "max", "-m", "2048", "-no-reboot", "-display", "none", "-serial", "mon:stdio",
            "-nic", "user,model=virtio-net-pci", "-drive",
            "if=virtio,format=raw,readonly=on,file=" + str(pdf).replace(",", ",,")]


if __name__ == "__main__":
    args = command()
    os.execvp(args[0], args)
