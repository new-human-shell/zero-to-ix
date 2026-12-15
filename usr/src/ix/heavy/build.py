#!/usr/bin/env python3
"""Produce one unprivileged root overlay by running the pinned ix port recipe."""
import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCES = {s['name']:s for s in json.loads(Path(__file__).with_name('sources.json').read_text())}
CODEX = 'codex-package-x86_64-unknown-linux-musl.tar.gz'
NIX = 'nix-2.36.0-x86_64-linux.tar.xz'
QEMU = 'qemu-system-x86_64-11.0.5-r0.apk'

def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)

def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def fetch(cache, name):
    spec = SOURCES[name]
    p = cache/name
    with (cache/(name+'.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if p.exists() and p.stat().st_size==spec['bytes'] and checksum(p)==spec['sha256']:
            return p
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            tmp=Path(f.name)
        try:
            run('curl','--proto','=https','--retry','3','-fsSL',spec['url'],'-o',tmp)
            if tmp.stat().st_size!=spec['bytes'] or checksum(tmp)!=spec['sha256']:
                raise ValueError('Source integrity check failed: '+name)
            os.replace(tmp,p)
        finally:
            tmp.unlink(missing_ok=True)
    return p

def unpack(archive, dest, strip=0):
    dest.mkdir(parents=True,exist_ok=True)
    run('tar','xf',archive,'--no-same-owner',f'--strip-components={strip}','-C',dest)

def compiler(cache):
    available=shutil.which('musl-gcc')
    if available:
        return str(Path(available).parent)
    tool=cache/'musl-1.2.6-host'
    with (cache/'musl-tools.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not (tool/'bin/musl-gcc').is_file():
            with tempfile.TemporaryDirectory(dir=cache) as work:
                source=Path(work)/'musl';unpack(cache/'musl-1.2.6.tar.gz',source,1)
                run('./configure','--disable-shared','--enable-wrapper=gcc',f'--prefix={tool}',cwd=source)
                run('make','-s','-j4',cwd=source);run('make','-s','install',cwd=source)
    return str(tool/'bin')

def build(name, output,cache):
    extras = {'codex':[CODEX,'codex.LICENSE','codex.NOTICE'],'nix':[NIX],
              'qemu':[s for s in SOURCES if s.endswith(('.apk','.txt'))],
              'xp':['xp.tar.gz','limine-binary.tar.xz','musl-1.2.6.tar.gz']}
    cache.mkdir(parents=True,exist_ok=True);output.parent.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda n:fetch(cache,n), ['ix.tar.gz',*extras[name]]))
    if output.exists():
        raise FileExistsError(f'{output} already exists; select an empty output path')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        w=Path(tmp);ix=w/'ix';root=w/'root';root.mkdir();unpack(cache/'ix.tar.gz',ix,1)
        port=ix/'src/sys'/name; src=port/'src'; tree=src/'tree'; src.mkdir()
        env=dict(os.environ,IX=str(ix),DESTDIR=str(root),LC_ALL='C')
        if name=='codex':
            unpack(cache/CODEX,tree)
            version=json.loads((tree/'codex-package.json').read_text())['version']; versiondir=src/version;versiondir.mkdir()
            for f in ('LICENSE','NOTICE'):shutil.copyfile(cache/('codex.'+f),versiondir/f)
        elif name=='nix':
            unpack(cache/NIX,tree,1)
        elif name=='qemu':
            # Expose complete APKs so the recipe also reads the release metadata.
            tree.mkdir();os.symlink(cache/QEMU,tree/'.download');unpack(cache/QEMU,tree)
            for item in extras[name]:os.symlink(cache/item,src/item)
        elif name=='xp':
            unpack(cache/'xp.tar.gz',tree,1);unpack(cache/'limine-binary.tar.xz',src/'limine',1)
            env['PATH']=compiler(cache)+os.pathsep+env['PATH']
        run('bash','build',cwd=port,env=env)
        os.rename(root,output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',choices=['codex','nix','qemu','xp']);p.add_argument('--output',required=True,type=Path);p.add_argument('--cache',type=Path,default=Path(os.environ.get('JWBOOK_CACHE',Path.home()/'.cache/jwnix'))/'heavy');a=p.parse_args();build(a.package,a.output.resolve(),a.cache.resolve())
