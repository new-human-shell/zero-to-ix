"""Fetch and check the exact bytes used for an ix package."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
store = Path(sys.argv[1])
lock = json.loads(Path(__file__).with_name('sources.json').read_text())
for name in sys.argv[2:]:
    item = lock[name]
    cached = store / item['filename']
    def check(path):
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != item['sha256']:
                raise ValueError(f'SHA-256 mismatch for {path}')
    if cached.exists():
        check(cached)
        continue
    with NamedTemporaryFile(dir=store, delete=False) as temp:
        part = Path(temp.name)
    try:
        subprocess.run(['curl','-fsSL','--proto','=https','--retry','3','-o',part,item['url']], check=True)
        check(part)
        part.replace(cached)
    finally:
        part.unlink(missing_ok=True)
