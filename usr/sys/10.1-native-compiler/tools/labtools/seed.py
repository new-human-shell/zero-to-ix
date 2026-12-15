"""Cache Zhao Jiong's preserved Linux 0.11 tools disk without running archive contents."""
from pathlib import Path
import fcntl
import hashlib
import os
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

URL = ("https://raw.githubusercontent.com/oldlinux-web/oldlinux-files/"
       "af7120d204d37af256fa9bbca1572e91f89b8ef0/bochs/linux-0.11-devel-060625.zip")
ARCHIVE = ("linux-0.11-devel-060625.zip", 19206776, "c077a08f7b2489c06e8cb5c6768427247438ca0b3eba01fa7bb1a3de6f3838bb")
DISK = ("hdc-0.11-new.img", 127631360, "61c136901658dfa38291382f0ef4933120fef7b716cf96fffebcb896d229b28a")

def verify(path, spec):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    if path.stat().st_size != spec[1] or digest.hexdigest() != spec[2]:
        raise ValueError(f"{path}: size or SHA-256 differs from the recorded disk")

def seed_disk():
    cache = Path(os.environ.get('JWBOOK_CACHE', Path.home()/'.cache/jwnix-volume-two')).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    archive, disk = cache/ARCHIVE[0], cache/DISK[0]
    with (cache/'0.11-media.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if disk.exists():
            verify(disk, DISK)
            return disk
        with tempfile.TemporaryDirectory(dir=cache) as scratch:
            folder = Path(scratch)
            if not archive.exists():
                part = folder/ARCHIVE[0]
                subprocess.run(['curl','--fail','--location','--retry','2','--silent',
                                '--show-error','--output',str(part),URL], check=True)
                verify(part, ARCHIVE)
                os.replace(part, archive)
            else:
                verify(archive, ARCHIVE)
            result = folder/DISK[0]
            with ZipFile(archive) as compressed:
                member = compressed.getinfo('linux-0.11-devel-060625/' + DISK[0])
                if member.file_size != DISK[1]:
                    raise ValueError('Unexpected disk member size')
                with compressed.open(member) as src, result.open('wb') as dst:
                    shutil.copyfileobj(src,dst)
            verify(result,DISK)
            os.replace(result,disk)
    return disk

if __name__=='__main__':
    print(seed_disk())
