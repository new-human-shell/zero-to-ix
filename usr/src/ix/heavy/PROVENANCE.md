# Four ix userland ports

The authoritative package list is lines 9–12 of `logos` at `new-human-shell/ix` commit `8ba3a9f9512482999237db00c6a587cd44b65639`. The build driver stages each package by executing that revision's original `src/sys/PACKAGE/build` under Bash. Its source URLs, complete byte counts and SHA-256 digests are in `sources.json`. The lock includes the companion Alpine APKs named by `src/sys/qemu/packages`, the separate Limine release and all fetched notices. The `xp` upstream URL in `logos` tracks Git HEAD. This book freezes the observed tree at `99fbb6deedf8f4511c68f85643ebcc5a3e41bf6b`.

| Port | Source input | What the port actually stages |
| --- | --- | --- |
| Codex | OpenAI Codex `rust-v0.177.3`, `codex-package-x86_64-unknown-linux-musl.tar.gz` | `bin/codex`, `bin/rg`, `bin/bwrap`, the LICENSE and NOTICE from the tagged source. |
| Nix | Nix 2.36.0 x86_64 Linux binary distribution | The 63-directory store closure, references, GC roots, certificate bundle link, wrappers, and `/bin/sh` link to the seeded BusyBox ash. |
| QEMU | QEMU 11.0.5-r0 from Alpine v3.24, with the package versions listed by ix | `qemu-system-x86_64`, the `ix` launcher, its loader and required libraries, BIOS and ROM files, package metadata and notices. |
| xp | `new-human-shell/xp` plus Limine 12.11.3 | The launchers and installer resources, static `iso`, `burn` and `subvolume`, the BIOS and EFI bootloaders, and the port's preserved C inputs and notices. |

The source snapshots of ix and xp identify Jason Wilkes as their commit author. Their port scripts and media helpers remain in the pinned source archives and retain their existing text. The book's `build.py`, `fixtures.py`, `fixtures/*.sh`, `fixtures/loopback.c`, `fixtures/letter.asm` and tutorial descriptions were written for this edition. The mock server implements a fixed local response to test the real client. It uses no account or remote service.

`build.py` invokes standard host tools, including Bash, curl, file utilities, tar, Python 3.11+, GCC, make and installed Linux UAPI headers. If `musl-gcc` is absent, the xp stage builds a host-side musl 1.2.6 wrapper from the hash-locked musl release. `fixtures.py` additionally requires a working x86-64 static C toolchain for the Codex loopback fixture and NASM for the QEMU floppy. The download cache is shared safely across parallel package builds. Requested outputs must be new directories. To repeat a guest test, boot a fresh copy of the same checkpoint and type `sh /book/PACKAGE.sh`.

- ix manifest and exact recipes: https://github.com/new-human-shell/ix/tree/8ba3a9f9512482999237db00c6a587cd44b65639
- Codex release: https://github.com/openai/codex/releases/tag/rust-v0.177.3
- Nix distribution: https://releases.nixos.org/nix/nix-2.36.0/
- Historical Alpine release inputs: https://dl-cdn.alpinelinux.org/alpine/v3.24/
- xp snapshot: https://github.com/new-human-shell/xp/tree/99fbb6deedf8f4511c68f85643ebcc5a3e41bf6b
- Limine release: https://github.com/Limine-Bootloader/Limine/releases/tag/v12.11.3

`alpine-sources.json` maps every QEMU APK to the package name, version, origin, source build commit, declared license and corresponding Alpine aports recipe. These values come from each hash-verified APK's `.PKGINFO`. The Codex release asset also publishes the upstream digest `385ad23ba6e5c83fecd3dba8e01f03b1aa3f86d183e0828a0e7af8699f0db850`, which agrees with the cached artifact. The SPDX notice URLs are fixed to commit `cc4fe1ac462bd3ad3c81a07234baf7d9541ee871` of `spdx/license-list-data`.
