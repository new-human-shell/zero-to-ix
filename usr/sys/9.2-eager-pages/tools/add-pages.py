"""Install the assembled page probe on a freshly constructed Minix disk."""
from pathlib import Path
from labtools.minix import Minix
import struct
import subprocess
import sys

disk, source = map(Path, sys.argv[1:])
text = disk.with_name("pages.text")
subprocess.run(["nasm", "-f", "bin", source, "-o", text], check=True)
payload = text.read_bytes()
header = struct.pack("<8I", 0o413, len(payload), 0, 0, 0, 0, 0, 0)
volume = Minix(disk, 1)
volume.put("/bin/pages", header.ljust(1024, b"\0") + payload, 0o755)
volume.sync()
