"""Copy the earlier manual and probe into the native development filesystem."""
from pathlib import Path
from labtools.minix import Minix

def install_manual(destination):
    root = Path(__file__).resolve().parent.parent
    source = Minix(root / "build/manual/root.img", 1)
    for path in ("/bin/man", "/bin/probe", "/usr/man/man1/cat.1", "/usr/man/man1/man.1"):
        inode = source.locate(path)
        destination.put(path, source.read(inode), source.inode(inode)[0] & 0o777)
    destination.add_tree(root / "rootfs/user", "/usr/src/early")
