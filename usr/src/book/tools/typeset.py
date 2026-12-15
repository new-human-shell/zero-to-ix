#!/usr/bin/env python3
"""Run LuaLaTeX until the contents and bookmarks stabilize."""
import os
from pathlib import Path
import subprocess

book = Path(__file__).resolve().parents[1]
root = book.parents[2]
out = Path(os.environ.get("ZERO_OBJ", root / "usr/obj")).resolve() / "book"
out.mkdir(parents=True, exist_ok=True)
previous = None
for _ in range(6):
    subprocess.run([os.environ.get("LUALATEX", "lualatex"), "-halt-on-error", "-interaction=nonstopmode",
                    "-jobname=Zero-to-ix", "-output-directory="+str(out), "book.tex"],cwd=book,check=True)
    refs = tuple(p.read_bytes() if p.exists() else b"" for p in
                 (out/"Zero-to-ix.toc",out/"Zero-to-ix.out",out/"Zero-to-ix.aux"))
    if refs == previous:
        print(out/"Zero-to-ix.pdf")
        break
    previous = refs
else:
    raise SystemExit("page references did not stabilize in six passes")
