#!/usr/bin/env python3
"""Read and boot the exact two files produced by make book."""
import json
import runpy
import subprocess

from checkpoint import catalog, select, snapshot
from disk import PDF, command


def text(pdf):
    return subprocess.check_output(["pdftotext", "-layout", pdf, "-"])


def read(pdf, original):
    subprocess.run(["qpdf", "--check", pdf], check=True)
    assert text(pdf) == original, "the typeset pages changed"
    with pdf.open("rb") as f:
        sector = f.read(512)
        assert sector.startswith(b"%PDF-1.7\r\n%") and sector[510:] == b"\x55\xaa"
        assert pdf.stat().st_size % 2048 == 0
        entry = sector.index(b"stream\n") + len(b"stream\n")
        assert sector[11:13] == bytes([0xeb, entry - 13])
        length = int(sector.split(b"/Length ")[1].split(b">")[0])
        f.seek(entry + length)
        assert f.readline() == b"\n" and f.readline() == b"endstream\n"
        f.seek(-6, 2)
        assert f.read() == b"%%EOF\n"
    print(f"PASS {pdf.name} contains the same {original.count(12)} pages and a boot sector", flush=True)
    return entry


def letter(pdf, entry):
    # Reuse the first lesson's VGA and CPU checks. Its loop has moved by
    # exactly the number of bytes we inserted in front of the program.
    first = snapshot(catalog()["0.0"])
    stage = json.loads((first / "stage.json").read_text())
    stage.update(image=str(pdf), drive="ide")
    for check in stage["checks"]:
        if check.get("register", [None])[0] == "eip":
            check["register"][2] = int(check["register"][2], 0) + entry
    runpy.run_path(str(first / "test.py"))["verify"](stage)
    print("PASS the web PDF runs 0.0 in real mode", flush=True)


def ix():
    table = catalog()
    latest = snapshot(table[select(table, "latest")])
    test = runpy.run_path(str(latest / "test.py"))
    guest = test["Guest"](command(), PDF.with_name("boot.log"), 900)
    try:
        guest.until("ix # ")
        guest.enter("head -c 8 /Zero-to-ix.pdf; echo")
        guest.until(r"^%PDF-1\.7\r?\n")
        test["enter_checked"](guest, "cd /usr/src/zero-to-ix && test -s usr/sys/0.0-one-cell/boot.asm && "
                              "test -x usr/src/ix/port/src/sys/toybox/build && cmp /etc/ix-ports etc/ix-ports && "
                              "echo hello > README.md && grep -qx hello README.md && cd /root", "BOOK-OK")
        guest.enter("sh /book/verify-installed.sh")
        guest.until(r"^IX-INSTALLED-SUITE-OK\r?$")
        guest.enter("exit")
        assert guest.p.wait(timeout=30) == 0
    finally:
        guest.close()
    print("PASS booted the PDF, read its header, tested ix and verified the source archives")


if __name__ == "__main__":
    original = text(PDF.parent / "print" / PDF.name)
    small = PDF.with_name("Zero-to-ix-0.0.pdf")
    letter(small, read(small, original))
    read(PDF, original)
    ix()
