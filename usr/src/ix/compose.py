#!/usr/bin/env python3
"""Build the twelve pinned ix ports and assemble the reader's x86-64 machine."""
import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
USR = HERE.parent.parent
KERNEL = USR / "sys/linux"
sys.path.insert(0, str(HERE / "system"))
from root import build, ports
from newc import write_archive, device_nodes
from guest import command, check

CACHE = Path(os.environ.get("ZERO_IX_CACHE", Path.home()/".cache/zero-to-ix")).expanduser().resolve()
SOURCE = Path(os.environ.get("IX_SOURCE_CACHE", CACHE/"source")).resolve()
HEAVY = {"codex", "qemu", "nix", "xp"}
LOCK = json.loads((HERE/"source-lock.json").read_text())
PORTS = [name for name, url in ports(HERE/"port")]

def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def source_file(name):
    item=LOCK[name]
    archive=SOURCE/item["file"]
    if not archive.exists():
        SOURCE.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=SOURCE,delete=False) as f:
            tmp=Path(f.name)
        try:
            subprocess.run(["curl","--proto","=https","-fsSL","--retry","3","-o",tmp,item["url"]],check=True)
            if file_sha(tmp)!=item["sha256"]: raise ValueError("Source digest mismatch: "+name)
            os.replace(tmp,archive)
        finally:
            tmp.unlink(missing_ok=True)
    if file_sha(archive)!=item["sha256"]: raise ValueError("Incorrect source digest: "+name)
    return archive

def get_layer(name,tree_id):
    stage=CACHE/"layers"/tree_id/name
    if stage.is_dir(): return stage
    stage.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=stage.parent) as d:
        out=Path(d)/"root"
        if name=="linux":
            archive=KERNEL/"linux-layer.tar.gz"
            if file_sha(archive)!="2dce8060f2818d12848b36f2556529d48a3a4c1687b3b10ce326838effd44621":
                raise ValueError("Incorrect ix Linux layer")
            out.mkdir()
            with tarfile.open(archive) as t:t.extractall(out,filter="data")
        elif name in HEAVY:
            cache=os.environ.get("IX_HEAVY_CACHE",CACHE/"heavy")
            subprocess.run([sys.executable,HERE/"heavy/build.py",name,"--output",out,"--cache",cache],check=True)
        else:
            subprocess.run([sys.executable,HERE/"base/layer.py",name,out],check=True)
        out.rename(stage)
    return stage

def source_shelf(stage,with_sources):
    src=stage/"usr/src"; linux=stage/"usr/sys/linux"
    src.mkdir(parents=True,exist_ok=True);linux.mkdir(parents=True,exist_ok=True)
    (src/"linux").symlink_to("../sys/linux")
    # The upstream /src namespace is used by ix's self-bootstrap. Its seeded
    # recipes are created by xp's original install hook after this overlay.
    (src/"ix").symlink_to("../../src/ix")
    shutil.copytree(KERNEL/"kernel",linux/"port-config")
    if not with_sources:return
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        files=dict(zip(PORTS,pool.map(source_file,PORTS)))
    for name,archive in files.items():
        folder=linux if name=="linux" else src/name
        folder.mkdir(exist_ok=True)
        shutil.copy2(archive,folder/archive.name)
        (folder/"archive").write_text(archive.name+"\n")
        # Make one translation unit readable immediately, including Linux init.
        marker=LOCK[name]["proof"]
        if marker:
            with tarfile.open(archive,"r|*") as tar:
                for m in tar:
                    if m.name.partition("/")[2]==marker and m.isfile():
                        dest=folder/marker;dest.parent.mkdir(parents=True,exist_ok=True)
                        with dest.open("wb") as out:shutil.copyfileobj(tar.extractfile(m),out)
                        break
                else: raise ValueError(f"{archive.name} has no {marker}")
    shutil.copy2(HERE/"source-lock.json",src/"sources.json")
    checks=[f"{LOCK[n]['sha256']}  /usr/src/{n}/{LOCK[n]['file']}" for n in PORTS]
    (src/"SHA256SUMS").write_text("\n".join(checks)+"\n")
    shutil.copy2(HERE/"source-tree",stage/"bin/source-tree")

def tree_digest(dirs):
    h=hashlib.sha256()
    for directory in dirs:
        for f in sorted(directory.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                h.update(str(f.relative_to(directory)).encode()+b"\0");h.update(bytes.fromhex(file_sha(f)))
    return h.hexdigest()

def fingerprint(kernel, with_sources):
    h = tree_digest([HERE, KERNEL])
    kernel_hash = file_sha(kernel) if kernel else "reference"
    values=(h,with_sources,kernel_hash,device_nodes(),expected_manifest().hex())
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def expected_manifest():
    repo=Path(os.environ.get("ZERO_ROOT", USR.parent))
    path=repo/"etc/ix-ports"
    if path.is_file():return path.read_bytes()
    return "".join("sys/"+name+"\n" for name in PORTS).encode()

def compose(out,kernel,with_sources):
    signature=fingerprint(kernel, with_sources)
    stamp=out/"etc/zero-build-id"
    if stamp.is_file() and stamp.read_text().strip()==signature:return
    if out.exists() and not stamp.is_file():raise SystemExit(f"Select an empty build location: {out}")
    layer_key=tree_digest([HERE/"base",HERE/"heavy",HERE/"port"])+file_sha(KERNEL/"linux-layer.tar.gz")[:12]
    layers={n:get_layer(n,layer_key) for n in PORTS}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".compose-") as d:
        tmp=Path(d);extra=tmp/"extra";book=extra/"book";book.mkdir(parents=True)
        for n in PORTS:
            if n in HEAVY:
                subprocess.run([sys.executable,HERE/"heavy/fixtures.py",n,"--output",extra],check=True)
            elif n!="linux":shutil.copy2(HERE/"base/checks"/(n+".sh"),book/(n+".sh"))
        shutil.copy2(HERE/"verify-installed.sh",book/"verify-installed.sh")
        shutil.copy2(HERE/"sources.sh",book/"sources.sh")
        source_shelf(extra,with_sources)
        if kernel:
            (extra/"boot").mkdir();shutil.copy2(kernel,extra/"boot/linux")
        staged=tmp/"merged";build(HERE/"port",staged,layers,[extra],True)
        if (staged/"etc/ix-ports").read_bytes()!=expected_manifest():
            raise ValueError("Built package manifest differs from etc/ix-ports")
        (staged/"etc/zero-build-id").write_text(signature+"\n")
        if out.exists():out.rename(tmp/"old")
        staged.rename(out)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=["root","image","test","run"])
    ap.add_argument("--kernel",type=Path,default=os.environ.get("KERNEL_IMAGE"))
    ap.add_argument("--out",required=True,type=Path,help="root directory for 'root'; build directory for other actions")
    ap.add_argument("--no-sources",action="store_true",help="11.1 runtime-only checkpoint")
    args=ap.parse_args();CACHE.mkdir(parents=True,exist_ok=True)
    out=args.out.resolve()
    with_sources=not args.no_sources
    with (CACHE/"build.lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.action=="root":
            compose(out,args.kernel,with_sources)
            return
        # Multiple tagged checkouts can boot the same immutable image.
        key=fingerprint(args.kernel,with_sources)
        machines=CACHE/"machines"
        machines.mkdir(exist_ok=True)
        machine=machines/key
        if not machine.is_dir():
            with tempfile.TemporaryDirectory(dir=machines) as d:
                tmp=Path(d);root=tmp/"root";frozen=tmp/"image";frozen.mkdir()
                compose(root,args.kernel,with_sources)
                write_archive(root,frozen/"root.cpio.gz")
                shutil.copyfile(root/"boot/linux",frozen/"linux")
                frozen.rename(machine)
    out.mkdir(exist_ok=True,parents=True)
    for name in ("linux","root.cpio.gz"):
        temp=out/(name+".new");temp.unlink(missing_ok=True)
        temp.symlink_to(machine/name);temp.replace(out/name)
    image=out/"root.cpio.gz"
    if args.action=="image":return
    # tmpfs sizes the root against available RAM while the compressed initrd
    # still occupies memory. The source archive adds 242 MiB to that root.
    ram = 2048 if args.no_sources else 3072
    cmd=command(out/"linux",image,ram,network=args.action=="run")
    if args.action=="run":os.execvp(cmd[0],cmd)
    tests=["verify-installed"] if args.no_sources else ["sources"]
    check(cmd,tests,out/"serial.log",900)
if __name__=="__main__":main()
