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

def seed(vm, disk, esp, root):
    # Synthetic neighbour entries, using the names and structure of Turing's ESP.
    enter_checked(vm, f"printf 'label: gpt\\nsize=128MiB,type=U\\ntype=L\\n' | sfdisk {disk} && "
                  f"mkfs.fat -F32 {esp} && /bin/mke2fs -q -t ext4 {root}", "PREPARED")
    enter_checked(vm, f"mount -t vfat {esp} /esp && cd /esp && mkdir -p EFI/BOOT EFI/systemd EFI/nixos EFI/wnix loader/entries && "
                  "cp /lib/systemd-bootx64.efi EFI/BOOT/BOOTX64.EFI && cp /lib/systemd-bootx64.efi EFI/systemd/systemd-bootx64.efi && "
                  "printf 'default nixos-keep.conf\\ntimeout 2\\n' >loader/loader.conf && "
                  "for n in nixos wnix; do echo $n >EFI/$n/fixture.efi; "
                  "printf 'title Existing %s\\nefi /EFI/%s/fixture.efi\\n' $n $n >loader/entries/$n-keep.conf; done && "
                  "sha256sum EFI/BOOT/* EFI/systemd/* EFI/nixos/* EFI/wnix/* loader/loader.conf loader/entries/* >/tmp/neighbours && cd / && umount /esp", "NEIGHBOURS-READY")
    enter_checked(vm, f"mkdir -p /target && mount {root} /target && echo preserve >/target/occupied && umount /target && "
                  f"if ix-install share {root} {esp}; then false; else mount {root} /target && "
                  "grep -qx preserve /target/occupied && rm /target/occupied && umount /target; fi", "OCCUPIED-ROOT-REJECTED")

def set_once(vm):
    # Select the newly added entry once in the disposable VM. The ordinary
    # systemd-boot default remains the original NixOS entry on the shared ESP.
    guid="4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"
    enter_checked(vm, "mount -t efivarfs efivarfs /sys/firmware/efi/efivars && "
                  "printf '\\007\\000\\000\\000i\\000x\\000.\\000c\\000o\\000n\\000f\\000\\000\\000' "
                  f">/sys/firmware/efi/efivars/LoaderEntryOneShot-{guid} && sync && umount /sys/firmware/efi/efivars", "ONESHOT")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("live","blank","share"))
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
        if a.mode=="blank":
            vm.enter("ix-install blank "+disk);vm.until("Type "+disk+" to continue:");vm.enter(disk)
        if a.mode=="share":
            seed(vm,disk,esp,root)
            vm.enter("ix-install share "+root+" "+esp)
        if drive:
            vm.until("Type "+root+" to install, or press Enter to cancel:");vm.enter(root)
            vm.until("^INSTALLED-ON-DISK\\r?$")
            checks.append("xp completed installation on ext4")
            if a.mode=="share":
                enter_checked(vm,f"mount {esp} /esp && cd /esp && sha256sum -c /tmp/neighbours && cd / && umount /esp","NEIGHBOURS-INTACT")
                set_once(vm)
                checks.extend(["Existing BOOTX64.EFI, systemd-boot, neighbouring entries and loader.conf retained all original digests",
                               "Occupied ext4 refused; a one-shot EFI variable selected ix for this test"])
    finally: vm.close()
    if drive:
        vm=start(a,"installed",drive,var,d)
        try:
            vm.until("ix # ")
            enter_checked(vm,f"grep -q '^/dev/.* / ext4 ' /proc/mounts && grep -q '^"+esp+" /boot vfat ' /proc/mounts && "
                          "grep -qx 'title ιχ' /boot/loader/entries/ix.conf && test -s /boot/EFI/ix/linux", "INSTALLED-EXT4-ESP")
            enter_checked(vm,"mount -t efivarfs efivarfs /sys/firmware/efi/efivars && "
                          "for rec in /sys/firmware/efi/efivars/LoaderInfo-*; do dd if=\"$rec\" bs=4 skip=1 2>/dev/null; done | tr -d '\\000' | grep -F systemd-boot","SYSTEMD-BOOT-RAN")
            vm.enter("/book/verify-installed.sh");vm.until("^IX-INSTALLED-SUITE-OK\\r?$")
            if a.mode=="share":
                enter_checked(vm,"grep -qx 'default nixos-keep.conf' /boot/loader/loader.conf && grep -qx 'title Existing wnix' /boot/loader/entries/wnix-keep.conf","NIXOS-WNIX-UNCHANGED")
            checks.append("Fresh disk-only UEFI boot via systemd-boot, ext4 mounted as / and its ESP mounted as /boot")
            checks.append("Installed 12-port suite: original Codex client, TCC, Nix, nested QEMU and xp")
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
