#!/usr/bin/env python3
"""Find, build, and boot a numbered kernel snapshot."""
import argparse
import csv
import fcntl
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
BOOK = ROOT / "usr/src/book"
WORK = Path(os.environ.get("ZERO_OBJ", ROOT / "usr/obj")).resolve()
ACTIONS = ("image", "run", "test", "iso", "install-test", "run-installed")

def catalog():
    with (BOOK / "checkpoints.tsv").open() as f:
        return {row["version"]: row for row in csv.DictReader(f, delimiter="\t")}

def select(table, version):
    if version == "latest":
        return list(table)[-1]
    if version.isdigit():
        version += ".0"
    if version not in table:
        raise SystemExit(f"Checkpoint {version!r} is unavailable here. Run make list.")
    return version

def snapshot(row):
    return ROOT / "usr/sys" / (row["version"] + "-" + row["slug"])

def fingerprint(source):
    result = hashlib.sha256()
    for path in sorted(source.rglob("*")):
        st = path.lstat()
        result.update(os.fsencode(path.relative_to(source)) + b"\0")
        result.update(str(st.st_mode).encode() + b"\0")
        if stat.S_ISLNK(st.st_mode):
            result.update(os.fsencode(os.readlink(path)) + b"\0")
        elif stat.S_ISREG(st.st_mode):
            with path.open("rb") as f:
                result.update(hashlib.file_digest(f, "sha256").digest())
    return result.hexdigest()

def work_copy(source, obj):
    key = fingerprint(source)
    stamp = obj / "source.sha256"
    tree = obj / "work"
    if tree.is_dir() and stamp.exists() and stamp.read_text().strip() == key:
        return tree
    with tempfile.TemporaryDirectory(dir=obj) as tmp:
        staged = Path(tmp) / "work"
        shutil.copytree(source, staged, symlinks=True)
        if tree.exists():
            shutil.rmtree(tree)
        staged.rename(tree)
        pending = Path(tmp) / "stamp"
        pending.write_text(key + "\n")
        pending.replace(stamp)
    return tree

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=(*ACTIONS, "list", "help", "where", "diff", "clean"))
    parser.add_argument("version", nargs="?", default="latest")
    parser.add_argument("--from", dest="previous")
    args = parser.parse_args()
    table = catalog()
    if args.action == "help":
        print("""make                Boot the newest checkpoint in this checkout
make boot           Same as make run (use AT=VERSION to choose a checkpoint)
make list           Show the versions and titles
make 0.0            Boot the first letter
make 1              Boot 1.0, the last machine of chapter 0
make 1.1            Boot the first change in chapter 1
make 1.1 ACTION=test  Build and exercise that machine in QEMU
make image AT=1.1   Build without starting an interactive guest
make where AT=1.1   Print the source directory for ordinary diff or an editor
make diff AT=1.1    Compare with the preceding complete source tree
make book           Bind the manuscript and the complete ix system into one PDF
make boot-book      Build the PDF and boot it as a read-only QEMU disk
make book-book-simple  Boot the existing PDF directly in QEMU
make first-book     Bind just the first machine and all the pages
make test-book      Check both PDFs and boot them in QEMU
make test-all       Check out, build, and boot every numbered checkpoint
make iso            Build the installation media at the end of the book""")
        return 0
    if args.action == "list":
        for row in table.values():
            print(f'{row["version"]:5} {row["title"]}')
        return 0
    version = select(table, args.version)
    source = snapshot(table[version])
    if args.action == "where":
        print(source.relative_to(ROOT))
        return 0
    if args.action == "diff":
        if not args.previous and version == next(iter(table)):
            parser.error("the first snapshot has no predecessor")
        prev = select(table, args.previous) if args.previous else list(table)[list(table).index(version)-1]
        status = subprocess.run(["diff", "-ru", snapshot(table[prev]), source]).returncode
        return 0 if status in (0, 1) else status
    if args.action in ("iso", "install-test", "run-installed") and int(version.split(".")[0]) < 12:
        parser.error("select an installation checkpoint from chapter 12")
    obj = WORK / version
    locks = WORK / "locks"
    locks.mkdir(parents=True, exist_ok=True)
    with (locks / version).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.action == "clean":
            if obj.exists(): shutil.rmtree(obj)
            return 0
        obj.mkdir(exist_ok=True)
        tree = work_copy(source, obj)
        env = {**os.environ, "ZERO_ROOT":str(ROOT), "ZERO_OBJ":str(WORK),
               "ZERO_STAGE":version, "ZERO_WORK":str(obj), "PYTHONDONTWRITEBYTECODE":"1"}
        # Dotted aliases belong to this outer Makefile; the child recipe sees only its action.
        env.pop("MAKEFLAGS", None)
        env.pop("MFLAGS", None)
        print(f'{version}  {table[version]["title"]}\n{source.relative_to(ROOT)}', flush=True)
        if (tree / "media.py").is_file() and Path("/etc/NIXOS").exists() and "IX_HOST_TOOLS" not in env:
            tools = obj / "installer-tools"
            subprocess.run(["nix-build", BOOK / "tools/installer.nix", "-o", tools],
                           check=True, stdout=subprocess.DEVNULL)
            env["IX_HOST_TOOLS"] = str(tools)
            env["PATH"] += os.pathsep + str(tools / "bin")
            env.setdefault("OVMF", str(tools / "OVMF"))
        return subprocess.run(["make", "--no-print-directory", args.action], cwd=tree, env=env).returncode

if __name__ == "__main__":
    sys.exit(main())
