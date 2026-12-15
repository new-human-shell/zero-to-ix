#!/usr/bin/env python3
"""Prove Linux 0.11 can build, boot, and reproduce its own kernel inside QEMU."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

from labtools.minix import Minix
from manual import install_manual

SOURCE_TYPES = {".c", ".h", ".s", ".S"}
FLOPPY = 1440 * 1024

BUILD_SCRIPT = """PATH=/bin:/usr/bin:/usr/local/bin
export PATH
cd /usr/sys/ix || exit 1
echo BUILD-START >/dev/tty1
gcc -v > /ccversion 2>&1
echo "Checking private source-only tree" > /cleanlog
for file in Image System.map boot/bootsect boot/setup tools/build tools/system */*.o */*/*.o */*.a */*/*.a
do
    if test -f "$file"; then
        echo "Removing preexisting $file" >> /cleanlog
        rm "$file" || exit 1
    fi
done
make > /buildlog 2>&1
status=$?
echo "$status" > /exitcode
sync
echo BUILD-DONE >/dev/tty1
"""

CHECK_SCRIPT = """PATH=/bin:/usr/bin:/usr/local/bin
export PATH
echo INPUT-READY >/dev/tty1
read answer </dev/tty0
case "$answer" in
    kernel) echo KEYBOARD-PASS >/dev/tty1 ;;
    *) echo KEYBOARD-FAIL >/dev/tty1 ;;
esac
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def install_sources(fs, root, banner):
    """Make a new directory containing only editor-visible inputs, never artifacts."""
    try:
        fs.locate("/usr/sys/ix")
    except FileNotFoundError:
        pass
    else:
        raise RuntimeError("The root fixture already contains /usr/sys/ix, choose the unchanged seed")
    fs.locate("/usr/sys/ix", True)
    count = 0
    fingerprint = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or (path.name != "Makefile" and path.suffix not in SOURCE_TYPES):
            continue
        name = path.relative_to(root).as_posix()
        data = path.read_bytes()
        if path.name == "Makefile":
            # The distributed GCC 1.40 lacks Linus's private string-instruction flag.
            data = data.replace(b"-mstring-insns", b"")
            if name == "Makefile":
                data = data.replace(b"ROOT_DEV=/dev/hd6", b"ROOT_DEV=/dev/hd1")
        if name == "init/main.c":
            anchor = b'\tprintf("%d buffers'
            if data.count(anchor) != 1:
                raise ValueError("Cannot locate init's first console write")
            data = data.replace(anchor, b'\tprintf("' + banner.encode() + b'\\n\\r");\n' + anchor)
        fs.put("/usr/sys/ix/" + name, data)
        fingerprint.update(name.encode() + b'\0' + hashlib.sha256(data).digest())
        count += 1
    return {"source_files": count, "source_tree_sha256": fingerprint.hexdigest()}


def read_file(fs, name):
    return fs.read(fs.locate(name))


def run_guest(floppy, hd, output, require_banner, keyboard, deadline, monitor):
    serial = output / "serial.txt"
    args = [
        os.environ.get("QEMU", "qemu-system-i386"), "-machine", "pc", "-accel", "tcg",
        "-m", "16", "-nic", "none", "-no-reboot", "-display", "none",
        "-rtc", "base=1991-12-08T12:00:00,clock=vm", "-boot", "a",
        "-drive", f"file={floppy},format=raw,if=floppy,readonly=on",
        "-drive", f"file={hd},format=raw,if=none,id=root",
        "-device", "ide-hd,drive=root,bus=ide.0,unit=0,cyls=410,heads=16,secs=38,bios-chs-trans=none",
        "-serial", f"file:{serial}", "-qmp", "stdio",
    ]
    start = time.monotonic()
    with (output / "qemu.log").open("wb") as errors:
        proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
        mon = None
        try:
            mon = monitor(proc, output)
            seen = False
            typed = False
            current_screen = ""
            while time.monotonic() - start < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("emulator exited before the guest finished")
                raw = serial.read_bytes() if serial.exists() else b""
                lines = raw.decode("ascii", "replace").splitlines()
                if not seen:
                    rows, _ = mon.display()
                    current_screen = "\n".join(row.replace("\0", " ").rstrip() for row in rows)
                    seen = not require_banner or require_banner in current_screen
                    if require_banner and seen:
                        (output / "boot-screen.txt").write_text(current_screen + "\n")
                if seen and keyboard and not typed and "INPUT-READY" in lines:
                    mon.type_text("kernel\n")
                    typed = True
                if seen and ((not keyboard and "BUILD-DONE" in lines)
                             or (typed and "KEYBOARD-PASS" in lines)):
                    return round(time.monotonic() - start, 2)
                if "KEYBOARD-FAIL" in lines:
                    raise RuntimeError("guest did not read the injected word")
                time.sleep(.15)
            rows, _ = mon.display()
            raise TimeoutError("guest exceeded deadline\n" + "\n".join(r.rstrip() for r in rows))
        finally:
            if proc.poll() is None and mon is not None:
                try:
                    mon.call("quit")
                except (RuntimeError, OSError):
                    pass
            if proc.poll() is None:
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            if mon is not None:
                mon.close()
            # No emulated disk may be read until QEMU closes its file handles.


def prepare_disk(original, destination, source, banner, startup=None):
    """Create an editable Minix root without overwriting an existing disk."""
    fs = Minix(original, 1)
    install_manual(fs)
    manifest = install_sources(fs, source, banner)
    if startup is None:
        profile = read_file(fs, "/etc/profile")
        fs.put("/etc/profile", profile + b"\nPATH=/bin:/usr/bin:/usr/local/bin\nexport PATH\n")
    else:
        fs.put("/etc/rc", startup.encode("ascii"))
    fs.image = destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb"):
        pass
    try:
        fs.sync()
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return manifest


def generation(boot, original_hd, source, out, banner, second, timeout, monitor):
    out.mkdir()
    disk = out / "root.img"
    seed = prepare_disk(original_hd, disk, source, banner, BUILD_SCRIPT)
    elapsed = run_guest(boot, disk, out, banner if second else None, False, timeout, monitor)
    fs = Minix(disk, 1)
    status = read_file(fs, "/exitcode").strip()
    for field in ("ccversion", "cleanlog", "buildlog"):
        try:
            content = read_file(fs, "/" + field)
        except FileNotFoundError:
            content = b""
        (out / (field + ".txt")).write_bytes(content)
    log = (out / "buildlog.txt").read_text(encoding="latin1")
    if status != b"0":
        raise RuntimeError(f"guest make returned {status!r}\n" + log[-2300:])
    cc = (out / "ccversion.txt").read_text(encoding="latin1")
    if "1.40" not in cc:
        raise RuntimeError("Unexpected guest GCC identification: " + cc)
    if not all(token in log for token in ("as86 ", "ld86 ", "gas ", "gar ", "gld ", "init/main.c", "mm/mm.o",
                                           "tools/build boot/bootsect", "Boot sector 512 bytes.")):
        raise RuntimeError("Incomplete assembler, compiler, linker or image-builder transcript")
    compiled = sum(line.startswith("gcc ") and " -c -o " in line for line in log.splitlines())
    if compiled != sum(p.suffix == ".c" for p in source.rglob("*.c")) - 1:
        raise RuntimeError(f"Unexpected count of guest-compiled kernel C files: {compiled}")
    product = read_file(fs, "/usr/sys/ix/Image")
    if not (512 < len(product) <= FLOPPY and product[508:512] == b"\x01\x03\x55\xaa"
            and banner.encode() in product):
        raise RuntimeError("Guest image lacks intended root device, signature, or freshly compiled banner")
    (out / "Image").write_bytes(product)
    (out / "boot.img").write_bytes(product.ljust(FLOPPY, b"\0"))
    del fs
    disk.unlink()
    return dict(**seed, guest_gcc=cc.strip(), guest_c_compiles=compiled, seconds=elapsed,
                image_bytes=len(product), image_sha256=digest(product), guest_make_exit=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True, help="the 0.11 kernel source directory")
    ap.add_argument("--disk", type=Path, required=True, help="unchanged OldLinux development hard disk")
    ap.add_argument("--prepare", type=Path, metavar="NEW_DISK", help="prepare an interactive development disk and exit")
    ap.add_argument("--seed", type=Path, help="first bootable floppy for the automated build")
    ap.add_argument("--out", type=Path, help="parent directory for the automated evidence")
    ap.add_argument("--timeout", type=int, default=300, help="wall-clock seconds per guest")
    ap.add_argument("--witness", help="optional hex token to replay a prior run")
    args = ap.parse_args()
    token = args.witness or secrets.token_hex(5)
    if not token or len(token)>20 or any(c not in "0123456789abcdef" for c in token):
        ap.error("witness must be 1–20 lowercase hexadecimal characters")
    source, disk = args.source.resolve(), args.disk.resolve()
    banner = "Compiled here " + token
    if args.prepare:
        if args.seed or args.out:
            ap.error("use --prepare by itself with --source, --disk and optional --witness")
        prepare_disk(disk, args.prepare.resolve(), source, banner)
        print(f"Prepared {args.prepare} with /usr/sys/ix; boot it and type cd /usr/sys/ix, then make.")
        return
    if not args.seed or not args.out:
        ap.error("an automated build requires both --seed and --out")
    from qemu import Monitor
    seed = args.seed.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    print("Guest-build evidence:", run, flush=True)
    if banner.encode() in seed.read_bytes():
        raise ValueError("Seed already has this run's banner; choose a new witness")
    report = {"witness": token, "seed_sha256":digest(seed.read_bytes()), "generations":[]}
    boot = seed
    for i in (1, 2):
        folder = run / f"generation-{i}"
        info = generation(boot, disk, source, folder, banner, i == 2, args.timeout, Monitor)
        report["generations"].append(info)
        print(f"G{i} guest make: 0; {info['guest_c_compiles']} C objects; Image {info['image_sha256']}",flush=True)
        boot = folder / "boot.img"
    first,second = report["generations"]
    if first["source_tree_sha256"] != second["source_tree_sha256"] or first["image_sha256"] != second["image_sha256"]:
        raise RuntimeError("The two clean guest builds differ")
    final = run / "reboot"
    final.mkdir()
    fs = Minix(disk, 1)
    fs.image = hd = final / "root.img"
    fs.put("/etc/rc", CHECK_SCRIPT.encode("ascii"))
    with hd.open("xb"):
        pass
    fs.sync()
    del fs
    report["reboot_seconds"] = run_guest(boot, hd, final, banner, True, args.timeout, Monitor)
    hd.unlink()
    report["fresh_boot_and_keyboard"] = True
    (run / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS: two byte-identical guest builds; the resulting kernel booted and answered a keyboard command.",flush=True)


if __name__ == "__main__":
    main()
