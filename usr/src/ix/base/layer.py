#!/usr/bin/env python3
"""Build one upstream ix port, then overlay its installed files into OUTPUT."""
import argparse
import fcntl
import os
from pathlib import Path
import subprocess

PORTS = ('toybox','musl','tinycc','cert','curl','wpa','git')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('port', choices=PORTS)
parser.add_argument('output', type=Path)
args = parser.parse_args()
kit = Path(__file__).resolve().parent
default_cache = Path(os.environ.get('JWBOOK_CACHE',Path.home()/'.cache/jwnix'))/'volume3/ix-base'
work = Path(os.environ.get('IX_WORK', default_cache)).expanduser().resolve()
work.mkdir(parents=True,exist_ok=True)
args.output.mkdir(parents=True,exist_ok=True)
with (work/'build.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    env = {**os.environ,'IX_WORK':str(work)}
    subprocess.run(['bash',kit/'build.sh',args.port],env=env,check=True)
    layer = work/'layers'/args.port
    subprocess.run(['cp','-a',str(layer)+'/.',args.output.resolve()],check=True)
