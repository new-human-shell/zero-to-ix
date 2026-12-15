"""Boot the attached EFI build and read characters back from its GOP pixels."""
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from test import Monitor

def read_first_rows(vm, path):
    vm.call("screendump", filename=str(path))
    with path.open("rb") as file:
        assert file.readline().strip() == b"P6"
        line = file.readline()
        while line.startswith(b"#"):
            line = file.readline()
        w, h = map(int, line.split())
        assert file.readline().strip() == b"255"
        pixels = file.read()
    scale = min(w // (80*8), h // (25*16))
    rows = []
    for y in range(5):
        cells = []
        for x in range(38):
            glyph=[]
            for row in range(13):
                byte = 0
                for bit in range(8):
                    i = 3 * ((16*y+row)*scale*w + (8*x+bit)*scale)
                    byte = byte*2 + int(any(pixels[i:i+3]))
                glyph.append(byte)
            cells.append(font.get(tuple(glyph), '?'))
        rows.append(''.join(cells))
    return rows

def wait_for(vm, expected, path):
    deadline=time.monotonic()+35
    while time.monotonic()<deadline:
        rows=read_first_rows(vm,path)
        if any(expected in row for row in rows):
            return
        time.sleep(.20)
    raise RuntimeError(f"Timed out reading {expected!r} from GOP framebuffer: {rows!r}")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--run",action="store_true")
    a=cli.parse_args()
    firmware=Path(os.getenv("OVMF","/usr/share/OVMF"))
    font_data=Path("efi/kernel/font.h").read_text()
    glyphs=re.findall(r"\{\s*((?:0x[0-9a-f]+(?:,\s*)?){13})\s*\}",font_data)
    assert len(glyphs)==95
    font={tuple(int(s,16) for s in re.findall(r"0x[0-9a-f]+",g)):chr(32+i) for i,g in enumerate(glyphs)}
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        shutil.copyfile(firmware/"OVMF_VARS_4M.fd",folder/"vars.fd")
        cmd=[os.getenv("QEMU64","qemu-system-x86_64"),"-machine","q35","-accel","tcg","-cpu","max","-m","256",
             "-nic","none","-no-reboot","-drive",f"if=pflash,readonly=on,format=raw,file={firmware}/OVMF_CODE_4M.fd",
             "-drive",f"if=pflash,format=raw,file={folder}/vars.fd","-drive","if=ide,format=raw,file=fat:rw:build/esp"]
        if a.run:
            sys.exit(subprocess.call(cmd))
        with subprocess.Popen(cmd+["-display","none","-qmp","stdio"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            try:
                vm=Monitor(proc,folder)
                wait_for(vm,"Successfully linked with C!",folder/"screen.ppm")
                vm.key("a");vm.key("ret");vm.key("b")
                rows=read_first_rows(vm,folder/"screen.ppm")
                assert rows[2].startswith("a") and rows[3].startswith("b"),rows
                print("PASS EFI: GOP rendered kernel banner, a, Enter, b")
            finally:
                proc.terminate()
                proc.wait(timeout=8)
