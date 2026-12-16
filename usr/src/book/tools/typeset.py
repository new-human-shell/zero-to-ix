#!/usr/bin/env python3
"""Run LuaLaTeX until the contents and bookmarks stabilize."""
import os
from pathlib import Path
import subprocess

book = Path(__file__).resolve().parents[1]
root = book.parents[2]
out = Path(os.environ.get("ZERO_OBJ", root / "usr/obj")).resolve() / "book" / "print"
out.mkdir(parents=True, exist_ok=True)
previous = None
print("Typesetting Zero to ιχ…", flush=True)
for _ in range(6):
    result = subprocess.run([os.environ.get("LUALATEX", "lualatex"), "-halt-on-error", "-interaction=nonstopmode",
                    "-jobname=zero-to-ix", "-output-directory="+str(out), "book.tex"],
                    cwd=book, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(result.stdout.decode(errors="replace"))
    refs = tuple(p.read_bytes() if p.exists() else b"" for p in
                 (out/"zero-to-ix.toc",out/"zero-to-ix.out",out/"zero-to-ix.aux"))
    if refs == previous:
        break
    previous = refs
else:
    raise SystemExit("page references did not stabilize in six passes")
