#!/usr/bin/env python3
"""Install only this checkpoint's tests into a guest root before creating its initramfs."""
import argparse
from pathlib import Path
import shutil
import subprocess

def install(package,output):
    source=Path(__file__).with_name('fixtures')
    dest=output/'book';dest.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source/(package+'.sh'),dest/(package+'.sh'))
    if package=='codex':
        binary=output/'bin/ix-loopback';binary.parent.mkdir(parents=True,exist_ok=True)
        cc = shutil.which('musl-gcc') or 'cc'
        subprocess.run([cc,'-std=gnu11','-Os','-Wall','-Wextra','-static','-s',source/'loopback.c','-o',binary],check=True)
    elif package=='qemu':
        image=dest/'letter.img';subprocess.run(['nasm','-f','bin',source/'letter.asm','-o',image],check=True)
        with image.open('r+b') as f:f.truncate(1474560)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',choices=['codex','nix','qemu','xp']);p.add_argument('--output',type=Path,required=True);a=p.parse_args();install(a.package,a.output.resolve())
