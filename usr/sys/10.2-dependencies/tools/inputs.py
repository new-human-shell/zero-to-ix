"""Pinned free historical inputs. The three compiler/runtime packages live outside Git."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

DEBIAN = "https://archive.debian.org/debian/dists/hamm/main/binary-i386/"
FILES = {
    "gcc.deb": (DEBIAN+"devel/gcc_2.7.2.3-4.8.deb",
                "89f6af604dcde45cd170e142ca84f891dbe68dec6fcac87f58b5f034cced390c"),
    "cpp.deb": (DEBIAN+"interpreters/cpp_2.7.2.3-4.8.deb",
                "59431885ab3fd9ecf9a8394e299a710d963c09597c48e0336fbe5d35f0123912"),
    "libc.deb": (DEBIAN+"base/libc6_2.0.7t-1.deb",
                 "8f97a359678ad21baee1c601c1efc12ac5192fb5ff208f4ccd85805aedf428b8"),
}

def acquire():
    cache = Path(os.getenv("JWBOOK_CACHE", Path.home()/".cache/jwnix-volume-one")).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in FILES.items():
        target = cache/name
        if target.exists():
            if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                raise SystemExit(f"Incorrect checksum for {target}. Move it aside, then retry.")
            continue
        with tempfile.NamedTemporaryFile(dir=cache) as tmp:
            subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error", "--retry", "2",
                            "--output", tmp.name, url], check=True)
            data = Path(tmp.name).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f"Incorrect downloaded checksum for {name}")
            # link() publishes only a completely written and verified download.
            try:
                os.link(tmp.name, target)
            except FileExistsError:
                if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                    raise SystemExit(f"Concurrent download mismatch for {target}")
    return cache

if __name__ == "__main__":
    print(acquire())
