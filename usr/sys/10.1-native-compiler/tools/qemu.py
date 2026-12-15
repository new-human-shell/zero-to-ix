#!/usr/bin/env python3
"""Boot one teaching commit. Read VGA, CPU registers and memory through QEMU's monitor."""
import argparse
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import tempfile
import time


def number(value):
    return int(str(value), 0)


def invocation(stage):
    drive = stage.get("drive", "floppy")
    image = Path(stage["image"])
    if not image.is_file():
        raise FileNotFoundError(f"{image} is missing. Run make image first.")
    args = [os.getenv("QEMU", "qemu-system-i386"), "-machine", "pc", "-accel", "tcg",
            "-m", str(stage.get("ram_mb", 16)), "-nic", "none", "-serial", "none",
            "-snapshot", "-no-reboot"]
    if drive != "custom":
        device, boot = {"floppy": ("floppy", "a"), "ide": ("ide", "c"),
                        "cdrom": ("ide", "d")}[drive]
        media = "cdrom" if drive == "cdrom" else "disk"
        args += ["-boot", "order=" + boot,
                 "-drive", f"file={image},format=raw,if={device},index=0,media={media}"]
    return args + stage.get("qemu_args", [])


class Monitor:
    def __init__(self, process, folder):
        self.output = process.stdout
        self.input = process.stdin
        self.pending = b""
        self.dump = folder / "bytes"
        if "QMP" not in self.message():
            raise RuntimeError("Invalid QMP greeting")
        self.call("qmp_capabilities")

    def close(self):
        self.output.close()
        self.input.close()

    def message(self):
        deadline = time.monotonic() + 15
        while b"\n" not in self.pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.output], [], [], remaining)[0]:
                raise RuntimeError("QMP timed out")
            block = os.read(self.output.fileno(), 65536)
            if not block:
                raise RuntimeError("QEMU closed the monitor (guest reset or emulator exited)")
            self.pending += block
        line, self.pending = self.pending.split(b"\n", 1)
        return json.loads(line)

    def call(self, command, **args):
        self.input.write((json.dumps({"execute": command, "arguments": args}) + "\n").encode())
        self.input.flush()
        while True:
            reply = self.message()
            if "error" in reply:
                raise RuntimeError(f"{command}: {reply['error']}")
            if "return" in reply:
                return reply["return"]

    def hmp(self, command):
        return self.call("human-monitor-command", **{"command-line": command})

    def physical(self, addr, size):
        self.call("pmemsave", val=addr, size=size, filename=str(self.dump))
        data = self.dump.read_bytes()
        if len(data) != size:
            raise RuntimeError("Short physical memory read")
        return data

    def port(self, addr):
        reply = self.hmp(f"i /b {addr:#x}")
        return int(reply.split("=")[-1].strip(), 16)

    def display(self):
        # Freeze while reading the indexed VGA controller. Restore its selected
        # register before resuming, even if the kernel was updating its cursor.
        self.call("stop")
        try:
            port = 0x3d4
            old = self.port(port)
            regs = []
            try:
                for index in (12, 13, 14, 15):
                    self.hmp(f"o /b {port:#x} {index}")
                    regs.append(self.port(port + 1))
            finally:
                self.hmp(f"o /b {port:#x} {old}")
            origin = regs[0] * 256 + regs[1]
            cursor = regs[2] * 256 + regs[3]
            ram = self.physical(0xb8000, 0x8000)[::2]
            start = origin % len(ram)
            cells = (ram + ram)[start:start + 2000].decode("cp437")
            rows = [cells[i:i + 80] for i in range(0, 2000, 80)]
            return rows, divmod((cursor - origin) % len(ram), 80)
        finally:
            self.call("cont")

    def key(self, combination):
        keys = [{"type": "qcode", "data": k} for k in combination.split("-")]
        self.call("send-key", keys=keys, **{"hold-time": 35})
        time.sleep(.065)

    def type_text(self, text):
        chars = {" ": "spc", "\n": "ret", "/": "slash", ".": "dot", ",": "comma",
                 "-": "minus", "_": "shift-minus", ":": "shift-semicolon", "=": "equal",
                 "|": "shift-backslash", ">": "shift-dot", "<": "shift-comma"}
        for c in text:
            if c.isascii() and c.isalnum():
                self.key(("shift-" if c.isupper() else "") + c.lower())
            else:
                self.key(chars[c])


def page_entry(vm, linear):
    # These early Linux kernels keep the page directory at physical zero, even in user mode.
    def word(address):
        return int.from_bytes(vm.physical(address, 4), "little")
    directory = word((linear >> 22) * 4)
    if not directory & 1:
        return 0
    return word((directory & 0xfffff000) + ((linear >> 12) & 1023) * 4)


def probe(vm, op, value):
    if op == "shared_frame":
        left, right, expected = value
        a = page_entry(vm, number(left))
        b = page_entry(vm, number(right))
        both_present = bool(a & b & 1)
        same = (a & 0xfffff000) == (b & 0xfffff000)
        return both_present and same == expected, [hex(a), hex(b)]
    if op == "pte":
        linear, mask, expected = map(number, value)
        entry = page_entry(vm, linear)
        return entry & mask == expected, hex(entry)
    if op in ("screen_at", "screen_contains", "cursor"):
        rows, cursor = vm.display()
        if op == "cursor":
            return cursor == tuple(value), list(cursor)
        if op == "screen_at":
            row, col, expected = value
            observed = rows[row][col:col + len(expected)]
            return observed == expected, observed
        screen = "\n".join(line.rstrip() for line in rows)
        return value in screen, screen
    if op == "free_memory":
        # setup leaves BIOS extended KiB in the boot parameter page.
        extended_kib = int.from_bytes(vm.physical(0x90002, 2), "little")
        end = min(16 << 20, (1 << 20) + (extended_kib << 10)) & ~4095
        free = end - (value << 20)
        return probe(vm, "screen_contains", f"Free mem: {free} bytes")
    if op == "memory":
        addr, expected = value
        expected = bytes.fromhex(expected)
        result = vm.physical(number(addr), len(expected))
        return result == expected, result.hex()
    if op == "register":
        reg, mask, expected = value
        reply = vm.hmp("info registers")
        match = re.search(r"\b" + re.escape(reg.upper()) + r"\s*=\s*([0-9a-fA-F]+)", reply)
        if not match:
            raise ValueError("Unknown register " + reg)
        result = int(match[1], 16)
        return result & number(mask) == number(expected), hex(result)
    raise ValueError("Unknown check " + op)


def run_checks(vm, stage):
    assertions = 0
    for check in stage["checks"]:
        (op, value), = check.items()
        if op == "key":
            vm.key(value)
            continue
        if op == "type":
            vm.type_text(value)
            continue
        deadline = time.monotonic() + stage.get("timeout", 8)
        while True:
            ok, observed = probe(vm, op, value)
            if ok:
                assertions += 1
                break
            if time.monotonic() > deadline:
                raise AssertionError(f"{op} expected {value!r}, observed {observed!r}")
            time.sleep(.075)
    if not assertions:
        raise ValueError("Checkpoint has no observable assertions")
    return assertions


def verify(stage):
    with tempfile.TemporaryDirectory(prefix="jwnix-qemu-") as directory:
        folder = Path(directory)
        args = invocation(stage) + ["-display", "none", "-qmp", "stdio"]
        with (folder / "qemu.log").open("w+") as log:
            proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
            vm = None
            try:
                vm = Monitor(proc, folder)
                return run_checks(vm, stage)
            except Exception:
                log.seek(0)
                print(log.read().strip(), file=sys.stderr)
                if vm and proc.poll() is None:
                    try:
                        rows, cursor = vm.display()
                        print("\n".join(s.rstrip() for s in rows).rstrip(), file=sys.stderr)
                        print(f"Hardware cursor {cursor}", file=sys.stderr)
                    except (OSError, RuntimeError, ValueError):
                        pass
                raise
            finally:
                if vm:
                    vm.close()
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", default="stage.json")
    parser.add_argument("--run", action="store_true", help="Boot interactively with QEMU's default display")
    args = parser.parse_args()
    path = Path(args.stage).resolve()
    os.chdir(path.parent)
    stage = json.loads(path.read_text())
    if args.run:
        subprocess.run(invocation(stage), check=True)
    else:
        count = verify(stage)
        for extra in stage.get("companions", []):
            companion = json.loads(Path(extra).read_text())
            count += verify(companion)
        if stage.get("selfhost"):
            subprocess.run(["make", "selfhost"], check=True)
        print(f"PASS {stage['id']} ({count} assertions)")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, RuntimeError, OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"FAIL: {error}")
