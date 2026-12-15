"""Copy the clean compiler disk and add the current checkout's lab source."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manual import install_manual
from minix import Minix
from seed import seed_disk

def prepare(output, lesson):
    seed = seed_disk()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fs = Minix(seed, 1)
    install_manual(fs)
    fs.add_tree(lesson, '/usr/src/lab')
    fs.sync(output)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('lesson', type=Path)
    args=p.parse_args()
    prepare(args.output,args.lesson)
