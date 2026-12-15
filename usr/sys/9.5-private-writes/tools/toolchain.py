"""Unpack the pinned historical compiler into the build directory."""
from pathlib import Path
import subprocess
import sys
from inputs import acquire

dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
cache = acquire()
for name in ("gcc.deb", "cpp.deb", "libc.deb"):
    subprocess.run(["dpkg-deb", "-x", cache / name, dest], check=True)
