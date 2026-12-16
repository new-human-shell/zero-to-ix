# Zero to ix

Keep the numbered source trees in `usr/sys` directly comparable. The order in
`usr/src/book/checkpoints.tsv` determines the latest machine and its predecessor.
Use a numbered commit subject and matching tag for a new checkpoint. Leave
maintenance commits unnumbered and preserve the historical tags.

`make boot`, `make run` and `make` boot the same selected source. Keep intermediate files
under `usr/obj` and use the pinned inputs in `usr/src/ix`. The NixOS installer
tool set lives in `usr/src/book/tools/installer.nix`. Keep the loader and
library paths valid inside the initramfs across the installer checkpoints.

Verify the live prompt with `make boot` and `cat /payload/etc/ix-ports`, then
type `exit`. Use `make test` for installation on a disposable QEMU disk.
Rebuild the PDF from the manuscript and its actual listings with `make book`.
The book and first program are published at `https://new-human-shell.org/#zero-to-ix`.

Write `zero-to-ix.pdf` beside the top-level Makefile. Boot that file as the
sole read-only disk in `make boot-book` and `make book-book-simple`.
Use the last installer from the catalog, its pinned Limine
and the same ix filesystem. Keep guest edits in RAM, expose the book disk at
`/zero-to-ix.pdf` and put the book sources in `/usr/src/zero-to-ix`. Run
`make test-book` to check the PDF pages and boot both editions.

`make first-book` makes the small web edition with the actual 0.0 program.
Copy `usr/obj/book/zero-to-ix-0.0.pdf` to `site/zero-to-ix.pdf` in
`thedynamiclinker/new-human-shell.org`. Keep the full disk out of Git.
