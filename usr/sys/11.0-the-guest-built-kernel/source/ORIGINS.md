# Source record for 10.4

Kernel and test baseline in the supplied src/0-volume-2 Git repository: f23fd1a79f993a68bfcbd1ac7a1393bb3f9d4c3a. The book snapshots keep an independent, editable linux/ tree.

The December 1991 Linux 0.11 source archive has SHA-256 660997a6b1f03ee5aadce0ac806ffa653dedf1dea6d82c6731f9c9ddf0092673. The adjacent patch records the host-tool and IDE adaptations on the release tree. The original comments credit the contributing authors. The preserver of the GNU developer disk is Zhao Jiong. Its compressed and expanded hashes, pinned URL and cache lock are in tools/labtools/seed.py. The host starts a seed kernel with GCC 2.7.2.3. The guest toolchain on the disk is GCC 1.40.

https://www.kernel.org/pub/linux/kernel/Historic/old-versions/linux-0.11.tar.gz

Our Minix shell, manual reader, manual pages, test programs and build harness were written for the teaching system. Section 9.1 reads the same disk as the previous chapter. The native developer disk in Chapter 10 carries /bin/man and /bin/probe from that disk; /usr/src/early contains their source and the associated shell and entry files.

Linus Torvalds, Computer History Museum oral history, interview by Grady Booch, object 102658325, pp. 18–19, discusses early native compilation and distinguishes rebuilding GCC from rebuilding the kernel. Our experiment tests the latter using the 0.11 release.

https://archive.computerhistory.org/resources/access/text/2012/10/102658325-05-01-acc.pdf
