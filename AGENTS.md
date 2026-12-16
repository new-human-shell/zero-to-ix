# Zero to ix

Keep the numbered source trees in `usr/sys` directly comparable. The order in
`usr/src/book/checkpoints.tsv` determines the latest machine and its predecessor.
Use a numbered commit subject and matching tag for a new checkpoint. Leave
maintenance commits unnumbered and preserve the historical tags.

`make boot`, `make run` and `make` boot the same selected source. Keep builds
under `usr/obj` and use the pinned inputs in `usr/src/ix`. The NixOS installer
tool set lives in `usr/src/book/tools/installer.nix`. Keep the loader and
library paths valid inside the initramfs across the installer checkpoints.

Verify the live prompt with `make boot` and `cat /payload/etc/ix-ports`, then
type `exit`. Use `make test` for installation on a disposable QEMU disk.
Rebuild the PDF from the manuscript and its actual listings with `make book`.
The book and first program are published at `https://new-human-shell.org/#zero-to-ix`.
Copy the rebuilt PDF to `site/zero-to-ix.pdf` in `thedynamiclinker/new-human-shell.org`.
