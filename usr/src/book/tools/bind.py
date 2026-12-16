#!/usr/bin/env python3
"""Put the disk in the first PDF stream without moving a single disk sector."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from checkpoint import BOOK, ROOT, WORK

OUT = WORK / "book"


def cover(disk, number, first):
    if first:
        size, entry = 512, 64
    else:
        size = disk.stat().st_size
        with disk.open("rb") as f:
            sector = f.read(512)
        # Limine jumps over its BPB. Reuse precisely the bytes it skips.
        if sector[0] != 0xeb or sector[510:] != b"\x55\xaa":
            raise ValueError("expected a Limine boot sector with a short jump")
        entry = 2 + sector[1]
        if sector[entry:entry+2] != b"\xfa\xfc":  # cli, cld
            raise ValueError("unexpected Limine entry point")

    binary = disk.with_suffix(".bin")
    subprocess.run([os.environ.get("NASM", "nasm"), "-f", "bin", "-o", binary,
                    f'-DOBJECT="{number}"', f'-DLENGTH="{size-entry}"', f"-DENTRY={entry}",
                    *(["-DFIRST"] if first else []), BOOK/"boot/cover.asm"], cwd=ROOT, check=True)
    header = binary.read_bytes()
    if len(header) != (size if first else entry):
        raise ValueError("cover does not fit the boot sector")
    with disk.open("wb" if first else "r+b") as f:
        f.write(header)
    return header.index(f"{number} 0 obj\n".encode())


def bind(pages, disk, first):
    # LuaLaTeX writes one classic xref section. Preserve even the free entries,
    # the trailer (bookmarks, metadata, IDs), and every original object number.
    body, start = pages.rsplit(b"\nstartxref\n", 1)
    xref = int(start.splitlines()[0])
    index, trailer = body[xref:].split(b"trailer\n")
    marker, span, *rows = index.splitlines(keepends=True)
    number = len(rows)
    if marker != b"xref\n" or span != f"0 {number}\n".encode() or any(len(r) != 20 for r in rows):
        raise ValueError("expected a single LuaLaTeX cross-reference table")
    size = f"/Size {number} ".encode()
    if size not in trailer:
        raise ValueError("trailer does not match xref")
    trailer = trailer.replace(size, f"/Size {number+1} /IxDisk {number} 0 R ".encode(), 1)

    offset = cover(disk, number, first)
    with disk.open("ab") as f:
        f.write(b"\nendstream\nendobj\n")
        # Replace the two original header lines with the bootable cover.
        version, comment, objects = body[:xref].split(b"\n", 2)
        if not version.startswith(b"%PDF-") or not comment.startswith(b"%"):
            raise ValueError("unexpected LuaLaTeX PDF header")
        shift = f.tell() + len(objects) - xref
        f.write(objects)
        for i, row in enumerate(rows):
            if row[17:18] == b"n":
                rows[i] = b"%010d" % (int(row[:10]) + shift) + row[10:]
        rows.append(b"%010d 00000 n \n" % offset)
        xref = f.tell()
        f.write(f"xref\n0 {len(rows)}\n".encode())
        f.writelines(rows)
        f.write(b"trailer\n" + trailer)
        # End on a whole ISO block. Keep %%EOF on the very last line.
        end = f"\nstartxref\n{xref}\n%%EOF\n".encode()
        f.write(b"\n" * (-(f.tell() + len(end)) % 2048))
        f.write(end)


if __name__ == "__main__":
    first = sys.argv[1] == "first"
    target = OUT / ("zero-to-ix-0.0.pdf" if first else "zero-to-ix.pdf")
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        disk = Path(folder) / target.name
        if not first:
            from disk import build
            build(disk)
        bind((OUT/"print/zero-to-ix.pdf").read_bytes(), disk, first)
        disk.replace(target)
    print(target)
