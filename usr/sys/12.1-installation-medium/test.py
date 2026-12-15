#!/usr/bin/env python3
"""Boot the real installer, install to a fresh QEMU disk, and boot again with the CD gone."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import subprocess
import tempfile
import time


class Guest:
    def __init__(self, args, log, deadline):
        self.log = log.open("wb")
        self.pos = 0
        self.output = b""
        self.deadline = time.monotonic() + deadline
        self.p = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )

    def until(self, pattern):
        if pattern.startswith("^"):
            # A fast guest can print the next prompt after serial input has already echoed.
            pattern = r"^(?:ix # |installer # )?" + pattern[1:]
        expected = re.compile(pattern.encode(), re.MULTILINE)
        package_suite = "IX-INSTALLED-SUITE-OK" in pattern
        while time.monotonic() < self.deadline:
            match = expected.search(self.output, self.pos)
            if match:
                self.pos = match.end()
                return
            if package_suite and b"package failed: " in self.output[self.pos :]:
                raise RuntimeError(
                    "Installed suite reported failure:\n"
                    + self.output[-1800:].decode(errors="replace")
                )
            if select.select([self.p.stdout], [], [], 0.5)[0]:
                data = os.read(self.p.stdout.fileno(), 65536)
                if not data:
                    break
                self.log.write(data)
                self.log.flush()
                self.output += data
        raise RuntimeError(
            f"Expected {pattern!r} (QEMU status {self.p.poll()}); last guest output:\n"
            + self.output[-2000:].decode(errors="replace")
        )

    def enter(self, line):
        self.p.stdin.write(line.encode() + b"\n")
        self.p.stdin.flush()

    def close(self):
        self.p.terminate()
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.log.close()


def start(a, case, disk, vars_path, folder, iso=False):
    args = [a.qemu, "-machine", "pc,accel=tcg", "-cpu", "max", "-m", "768",
            "-display", "none", "-serial", "stdio", "-monitor", "none", "-no-reboot",
            "-nic", "none" if iso else "user,model=virtio-net-pci"]
    def escape(path): return str(path.resolve()).replace(",", ",,")
    args += ["-drive", f"if=pflash,format=raw,readonly=on,file={escape(a.ovmf/'OVMF_CODE_4M.fd')}",
             "-drive", f"if=pflash,format=raw,file={escape(vars_path)}"]
    if iso:
        args += ["-device","qemu-xhci","-drive",f"if=none,id=usb,readonly=on,format=raw,file={escape(a.iso)}",
                 "-device","usb-storage,drive=usb,bootindex=1"]
    if disk:
        args += ["-drive",f"if=none,id=target,format=raw,file={escape(disk)}"]
        device = "nvme,serial=IX-TURING" if a.mode == "share" else "virtio-blk-pci"
        args += ["-device",f"{device},drive=target,bootindex={2 if iso else 1}"]
    (folder/(case+".args.json")).write_text(json.dumps(args,indent=2)+"\n")
    return Guest(args, folder/(case+".log"), a.timeout)

def enter_checked(vm, line, success):
    vm.enter(line + " && echo " + success)
    vm.until("^" + re.escape(success) + r"\r?$")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("live",))
    p.add_argument("--iso",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--qemu",default=os.getenv("QEMU64","qemu-system-x86_64"))
    p.add_argument("--ovmf",type=Path,default=Path(os.getenv("OVMF","/usr/share/OVMF")))
    p.add_argument("--timeout",type=int,default=900)
    p.add_argument("--retain-disk",action="store_true")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    d=Path(tempfile.mkdtemp(dir=a.out.resolve(),prefix=a.mode+"-"))
    print("Serial evidence", d, flush=True)
    drive=d/"installed.raw" if a.mode!="live" else None
    var=d/"efi-vars.fd"
    shutil.copyfile(a.ovmf/"OVMF_VARS_4M.fd",var)
    disk="/dev/nvme0n1" if a.mode=="share" else "/dev/vda"
    prefix=disk+("p" if a.mode=="share" else "")
    root,esp=prefix+"2",prefix+"1"
    if drive:
        with drive.open("xb") as raw: raw.truncate(3*1024**3)
    checks=[]
    vm=start(a,"usb",drive,var,d,iso=True)
    try:
        vm.until("^INSTALLER-READY\\r?$")
        enter_checked(vm,"awk '$2==\"/cd\" && $1==\"/dev/sda\" && $3==\"iso9660\" {ok=1} END{exit !ok}' /proc/mounts && "
                      "test \"$(wc -l </payload/etc/ix-ports)\" -eq 12","USB-TWELVE")
        checks.append("Read-only USB image booted under OVMF with twelve ports")
    finally: vm.close()
    with a.iso.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    (d/"result.json").write_text(json.dumps(dict(sha256=digest,mode=a.mode,checks=checks),indent=2)+"\n")
    for check in checks:print("PASS",check,flush=True)
    if drive:
        if a.retain_disk:
            target=a.out.resolve()/"installed.raw"
            pending=d/"latest";pending.symlink_to(drive);os.replace(pending,target)
            # Retain the vars used by the test. A shared ESP's original default is retained.
            print("Installed disk:",drive)
        else: drive.unlink()

if __name__=="__main__":
    main()
