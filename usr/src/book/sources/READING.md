# Reading the donor trees

A path below begins at `src/` in the supplied `zero-to-ix.tar.gz`. A checkout may contain several generations of one file. Record both the revision and the pathname when borrowing its idea. Each teaching checkout can then change the implementation and still point a reader back to the right page.

| Donor | What is actually there | What to follow |
| --- | --- | --- |
| jwnix | Jason Wilkes's 2014 snapshots imported in 2018, later repairs, a human/inhuman branch experiment and modern tooling. The attached master contains 52 ancestral commits. Its repository has 68 commits across all refs. | `9bc7b65` is the first imported state. `a8d92e3` is the 2018 endpoint. Later work includes the linker-script repair at `8e3289e`, AMD64 work at `bf52e98` and the debugger target at `10a7b5c`. Preserve their distinct dates. |
| unix | A **modern translation** of the PDP-7 system into C and x86 assembler. The annotated C lives in `unix-in-c/s1.c` through `s8.c` and neighboring command files. | Read `s2.c:sys_open` for the path-to-descriptor handoff, `s8.c:coldentry` for fetching init and `s3.c:sys_fork` for the port's inline-child convention. The upstream names beside the C routines lead back to the restored PDP-7 listings. |
| ken | A makefile and editorial instructions for fetching the PDP-7 snapshot at `d0d404ce50489bf40a96165ff2fa7291194301b1`. | The same snapshot is **already recoverable offline** from the attached `unix-v1` Git store. For instance, run `git -C src/unix-v1 show d0d404c:s2.s`. |
| unix-v1 | Printed First Edition kernel listings transcribed into PDP-11 assembly. The recovered development snapshot is `c5f80c9`. The earlier PDP-7 snapshot belongs to another generation. | `u1.s:sysopen`, `u2.s:namei`, and `u5.s:iget` take the reader from an open request and a name to an inode. `sh.s` shows the prompt and command interpreter. The dates in reconstructed Git history describe source snapshots. |
| unix-man-1971 | The index and a checksum-pinned download rule for Thompson and Ritchie's *Unix Programmer's Manual*, First Edition, November 3, 1971. The scan itself lives at TUHS. | `Makefile` identifies the scan by SHA-256 `61f23fbf8dec78ae0d3cd901b072ed8293b15947b4d8fb36591600732deec202`. For an example of the later installed manual hierarchy, see V7 `usr/man/man1/man.1`. |
| linux-0.01 | `8331b82` is the preserved September 1991 release. The three newer commits adapt the build, BIOS boot, root image and debugging. | Read the initial revision of `mm/memory.c`, `fs/namei.c` and `kernel/system_call.s` for historical ideas. The attached head's `tools/mkroot.py` belongs to the modern teaching port. |
| git and noelf | The original Git plumbing from `e83c516` is followed by build and debugger edits. The noelf project maps small raw programs and calls them. | These are sources for later studies of object storage and loaders. The twelve-port ix endpoint uses its manifest's Git port. |
| 0-volume-1, 0-volume-2 and 0-volume-3 | Earlier teaching implementations, their manuscript sources and saved tests. The three standalone books have 88, 32 and 34 pages. | The Volume II tag ends on a native Linux 0.11 kernel build. Volume III includes the original Linux 7.3.8 source archive and a corresponding prebuilt teaching kernel. Its published receipt refers to `539eb8f`; the attached main is `72bb7ca`. Their differences are the twelve per-port Makefiles whose symlinks became empty files. The original link target is `../../Makefile`. |

## The Seventh Edition directory map

The pinned Research V7 Development snapshot places commands in `bin`, device entries in `dev` and configuration in `etc`. Under `usr`, `src/cmd` houses command source, `sys/sys` houses kernel C, `sys/dev` houses drivers, `sys/h` holds kernel headers, and `man/man1` holds command manual pages. The course borrows these roles. Modern firmware, x86 source layout and an editable book have their own needs. The snapshot also contains modern archival metadata at its root.

- [V7 tree, fixed revision](https://github.com/dspinellis/unix-history-repo/tree/e005199fcbe9d3676ddf72c1d31dd42f7216ad8a)
- [V7 pathname lookup](https://github.com/dspinellis/unix-history-repo/blob/e005199fcbe9d3676ddf72c1d31dd42f7216ad8a/usr/sys/sys/nami.c)
- [V7 manual lookup](https://github.com/dspinellis/unix-history-repo/blob/e005199fcbe9d3676ddf72c1d31dd42f7216ad8a/usr/man/man1/man.1)
- [First Edition development tree](https://github.com/dspinellis/unix-history-repo/tree/c5f80c96b19c60b2f1ef089b03eab7c0a986c4de)
- [PDP-7 development tree](https://github.com/dspinellis/unix-history-repo/tree/d0d404ce50489bf40a96165ff2fa7291194301b1)
- [First Edition manual](https://www.tuhs.org/Archive/Distributions/Research/Dennis_v1/UNIX_ProgrammersManual_Nov71.pdf)

## Extent of the input review

The gzip tar has 3,234 entries, including 2,703 regular files. All regular members were read and fingerprinted. All eleven PDFs were opened and their page text extracted, including the repeated copies of the three books. All twelve embedded Git stores passed full Git object integrity checks, and every commit summary was read. Nested source distributions were streamed by file; the supplied Linux 7.3.8 tar contains 96,006 regular files. Debian package file lists, kernel artifacts, initramfs and source bundles were accounted for. These checks distinguish files present from fetched references and from behavior that requires a boot test. The adjacent machine-readable record includes exact revisions, checksums, archive counts and PDF lengths.
