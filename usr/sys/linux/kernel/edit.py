#!/usr/bin/env python3
"""Add a private, built-in JWNIX terminal device to a Linux 7.3.8 source tree."""
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
misc = Path(sys.argv[1]).resolve() / "drivers/misc"
stanza = """
config JWNIX_SCREEN
    bool "JWNIX virtual VGA cells"
    help
      Expose the JWNIX terminal renderer through /dev/jwnix. Writes draw
      characters. Reads return the 80 by 25 VGA text cells as byte pairs.

"""
config = misc / "Kconfig"
text = config.read_text()
if "config JWNIX_SCREEN" not in text:
    before, separator, after = text.rpartition("endmenu")
    if not separator:
        raise ValueError("Expected the misc devices menu in Linux 7.3.8")
    config.write_text(before + stanza + separator + after)
makefile = misc / "Makefile"
line = "obj-$(CONFIG_JWNIX_SCREEN) += jwnix-screen.o"
if line not in makefile.read_text().splitlines():
    with makefile.open("a") as out:
        out.write("\n" + line + "\n")
for name in ("jwnix-screen.c", "jwnix-terminal.inc"):
    shutil.copyfile(here / name, misc / name)
