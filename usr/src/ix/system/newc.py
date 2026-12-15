"""Write a gzip-compressed Linux initramfs, preserving modes and symbolic links."""
import argparse
import gzip
import os
from pathlib import Path
import shutil
import stat
import tempfile

def device_nodes():
    repo = Path(os.environ.get("ZERO_ROOT", Path(__file__).resolve().parents[4]))
    table = repo / "dev/nodes"
    lines = table.read_text().splitlines() if table.is_file() else ["console 0600 5 1", "null 0666 1 3"]
    nodes = []
    for line in lines:
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, mode, major, minor = line.split()
        if not name.isidentifier() or any(n[0] == "dev/" + name for n in nodes):
            raise ValueError(f"Invalid or duplicate device name: {name}")
        nodes.append(("dev/" + name, int(mode, 8), int(major), int(minor)))
    return nodes


def write_archive(root, out):
    root=Path(root)
    out=Path(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as tmp:
        temp=Path(tmp.name)
    try:
        with temp.open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",compresslevel=1,mtime=0) as archive:
            inode=0
            def entry(name,mode,size=0,target=None,data=None,major=0,minor=0):
                nonlocal inode
                inode+=1
                name=os.fsencode(name)+b"\0"
                values=(inode,mode,0,0,1,0,size,0,0,major,minor,len(name),0)
                archive.write(b"070701"+b"".join(f"{v:08x}".encode() for v in values)+name)
                archive.write(bytes(-(110+len(name))%4))
                if size:
                    if target:
                        with target.open("rb") as stream: shutil.copyfileobj(stream,archive,1024*1024)
                    else: archive.write(data)
                archive.write(bytes(-size%4))
            for p in sorted(root.rglob("*"),key=lambda p:os.fsencode(p.relative_to(root))):
                name=str(p.relative_to(root)); info=p.lstat()
                if p.is_symlink():
                    data=os.fsencode(os.readlink(p));entry(name,info.st_mode,len(data),data=data)
                elif stat.S_ISREG(info.st_mode):
                    entry(name,info.st_mode,info.st_size,target=p)
                elif stat.S_ISDIR(info.st_mode):
                    entry(name,info.st_mode)
                elif stat.S_ISCHR(info.st_mode) or stat.S_ISBLK(info.st_mode):
                    entry(name,info.st_mode,major=os.major(info.st_rdev),minor=os.minor(info.st_rdev))
                else: raise ValueError("unsupported initramfs file: "+str(p))
            for name,mode,major,minor in device_nodes():
                if not (root/name).exists():entry(name,stat.S_IFCHR|mode,major=major,minor=minor)
            entry("TRAILER!!!",0)
        os.replace(temp,out)
    finally:
        temp.unlink(missing_ok=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root");p.add_argument("out")
    a=p.parse_args();write_archive(a.root,a.out)
