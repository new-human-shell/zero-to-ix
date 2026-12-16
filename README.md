# Zero to ιχ

[Read the book (PDF)](https://new-human-shell.org/zero-to-ix.pdf) · [Build guide](usr/src/book/BUILD.md) · [Installer guide](usr/src/book/INSTALL.md)

The first computer in this book knows how to put an `A` in the top left corner of the screen. Here’s [the whole program](usr/sys/0.0-one-cell/boot.asm).

On x86-64 Linux with Python 3.11+, GNU Make, NASM and QEMU for x86, try it.

```sh
git clone https://github.com/new-human-shell/zero-to-ix.git
cd zero-to-ix
make 0.0
```

Close QEMU. Change `0x0741` to `0x0742` in `usr/sys/0.0-one-cell/boot.asm` and run `make 0.0` again. What changed?

Each numbered section gives you another machine you can boot. Follow a keystroke into the kernel, give a shell its own process, and have an early Linux system compile the kernel you boot next. For ix we move to a modern Linux kernel and bring along the source, a compiler, Git, Nix and Codex.

| Command | What you get |
| --- | --- |
| `make list` | The numbered sections in reading order |
| `make 6.5` | The first call to `fork` |
| `make where AT=6.5` | The directory you can edit |
| `make diff AT=6.5` | What changed since 6.4 |
| `make test AT=6.5` | The QEMU checks for that section |
| `make first-book` | All the pages with the first machine in the boot sector |
| `make book` | The full ix system in `usr/obj/book/Zero-to-ix.pdf` |
| `make boot-book` | Build the book and boot that very PDF in QEMU |
| `make book-book-simple` | Boot the existing PDF directly in QEMU |
| `make test-book` | Read both PDFs, verify the A and exercise all twelve ports |

## Boot the book

With the [host tools](usr/src/book/BUILD.md#host-tools) installed, run `make boot-book`. The first build fetches the pinned ix inputs. Leave the first menu entry selected. At `ix #`, ask the computer for the first eight bytes of its boot disk.

```sh
head -c 8 /Zero-to-ix.pdf
echo
cat /etc/ix-ports
cat /usr/src/zero-to-ix/usr/sys/0.0-one-cell/boot.asm
exit
```

You should see `%PDF-1.7`, the twelve ports and the program that prints A. Your edits live in RAM. You can [boot the PDF on its own](usr/src/book/BUILD.md#boot-a-pdf) or open it in a reader and turn to the last page to see how it works.

## Boot the installer

Install the [host tools](usr/src/book/BUILD.md#host-tools) and run `make boot`. The first build downloads and verifies the pinned inputs. Later boots reuse the local build. Leave the serial entry selected and wait for `installer #`.

```sh
cat /payload/etc/ix-ports
cat /payload/usr/src/linux/init/main.c
exit
```

The installer mounts ix read-only. No target disk is attached by default. To install on a disposable virtual disk and boot the installed system, run `make install-test` followed by `make run-installed`.
