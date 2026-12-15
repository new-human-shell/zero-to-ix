"""Build one numbered installer checkpoint and exercise it using regular files."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ["ZERO_ROOT"]).resolve()
OBJ = Path(os.environ.get("ZERO_OBJ", REPO / "usr/obj")).resolve()
OUT = Path(os.environ.get("ZERO_WORK", OBJ / HERE.name)).resolve()
MODE = (HERE / "mode").read_text().strip()
PY = sys.executable

def run(*args, **options):
    subprocess.run(list(map(str,args)),check=True,**options)

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def replace_link(path, target):
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        link=Path(temp)/"new";link.symlink_to(os.path.relpath(target, path.parent))
        link.replace(path)

def squashfs(stage,cache,prefix):
    stamp=stage/"etc/zero-build-id"
    if not stamp.is_file():
        raise SystemExit("IX_ROOT must name a root produced by usr/src/ix/compose.py")
    signature=stamp.read_text().strip()
    if len(signature)!=64 or any(c not in "0123456789abcdef" for c in signature):
        raise SystemExit("Invalid ix root build stamp")
    target=cache/("root-"+signature+".sfs")
    if not target.is_file():
        from media import binary
        env=dict(os.environ)
        if prefix != Path("/"):env["LD_LIBRARY_PATH"]=str(prefix/"usr/lib/x86_64-linux-gnu")
        with tempfile.TemporaryDirectory(dir=cache) as temp:
            image=Path(temp)/"root.sfs"
            run(binary("mksquashfs",prefix),stage,image,"-noappend","-all-root","-comp","zstd","-Xcompression-level","8",
                "-processors","2","-no-progress","-no-xattrs","-all-time","0","-mkfs-time","0",env=env)
            image.replace(target)
    return target

def image():
    cache=Path(os.getenv("IX_MEDIA_CACHE",OBJ/"ix-media")).resolve()
    cache.mkdir(exist_ok=True,parents=True)
    prefix=Path(os.getenv("IX_HOST_TOOLS","/")).resolve()
    stage=Path(os.getenv("IX_ROOT",OBJ/"ix-root")).resolve()
    override=os.getenv("KERNEL_IMAGE") or os.getenv("KERNEL")
    if not os.getenv("IX_ROOT"):
        args=[PY,REPO/"usr/src/ix/compose.py","root","--out",stage]
        if override:args.extend(["--kernel",override])
        run(*args)
    kernel=stage/"boot/linux"
    if override and sha(Path(override))!=sha(kernel):
        raise SystemExit("Recompose IX_ROOT with your replacement kernel first; ISO and installed OS must match")
    with (cache/"media.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        payload=squashfs(stage,cache,prefix)
        limine=cache/"limine";limine.mkdir(exist_ok=True)
        archive=limine/"limine-binary.tar.xz"
        if not archive.exists():shutil.copy2(HERE/"limine-binary.tar.xz",archive)
        run(PY,HERE/"fetch-limine.py",limine,stdout=subprocess.DEVNULL)
        recipe_stamp=OUT/"recipe.sha256"
        previous=recipe_stamp.read_text().strip() if recipe_stamp.exists() else ""
        h=hashlib.sha256()
        for filename in ["mode","driver.py","media.py","init","limine.conf","ix-install","ix-start","systemd-bootx64.efi","systemd-boot.copyright"]:
            p=HERE/filename
            if p.is_file():h.update(bytes.fromhex(sha(p)))
        h.update(payload.name.encode())
        h.update(bytes.fromhex(sha(kernel)))
        h.update(str(prefix).encode())
        key=h.hexdigest(); iso=OUT/"ix.iso"
        if not iso.exists() or key!=previous:
            with tempfile.TemporaryDirectory(dir=OUT) as t:
                args=[PY,HERE/"media.py","--root",stage,"--kernel",kernel,"--limine",limine,"--out",t,
                      "--host-tools",prefix,"--payload",payload]
                if MODE=="live":args.append("--live-only")
                run(*args)
                (Path(t)/"ix-install.iso").replace(iso)
                Path(t,"key").write_text(key+"\n")
                Path(t,"key").replace(OUT/"recipe.sha256")
        replace_link(OBJ/"ix.iso",iso)
        return iso

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("task",choices=("image","iso","run","test","install-test","run-installed"));a=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    qemu=os.getenv("QEMU64","qemu-system-x86_64")
    firmware=Path(os.getenv("OVMF","/usr/share/OVMF")).resolve()
    if a.task=="run-installed":
        disk=Path(os.getenv("DISK",OBJ/"installed.raw")).resolve(strict=True)
        os.execv(sys.executable,[PY,str(HERE/"run-installed.py"),str(disk),"--uefi",str(firmware),"--qemu",qemu])
    iso=image()
    if a.task in ("image","iso"):
        print(iso);return
    if a.task=="run":
        args=[qemu,"-machine","pc,accel=tcg","-cpu","max","-m","1024","-display","none","-serial","mon:stdio",
              "-nic","user,model=virtio-net-pci","-boot","order=d","-cdrom",str(iso)]
        if os.getenv("DISK"):
            disk=Path(os.environ["DISK"]).resolve(strict=True)
            if not disk.is_file():p.error("DISK must be a regular QEMU raw image")
            args+=["-drive","if=virtio,format=raw,file="+str(disk).replace(",",",,")]
        os.execvp(qemu,args)
    evidence=OUT/"evidence"
    mode=MODE
    retain=a.task=="install-test"
    # A retained disk is a new standalone installation with ix as its ordinary default.
    if retain and MODE=="share":mode="blank"
    args=[PY,HERE/"test.py",mode,"--iso",iso,"--out",evidence,"--ovmf",firmware,"--qemu",qemu]
    if retain:args.append("--retain-disk")
    run(*args)
    if retain and MODE!="live":replace_link(OBJ/"installed.raw",(evidence/"installed.raw").resolve())

if __name__=="__main__":main()
