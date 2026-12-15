# Source record for 9.2

Kernel and test baseline in the supplied src/0-volume-2 Git repository: 3723d85022bb127ad3f5c7327eb2b69fbc4a50d7. The book snapshots keep an independent, editable linux/ tree.

The 0.10 baseline follows v0.10 in Nicolas Pitre’s archive, commit be068f1a017608faa9b4a0652686426df2e87689. The archive records uncertainty about the exact release date and possible later changes. The adjacent PC build and device patch establishes the bootable baseline. Sections 9.3–9.5 apply selected demand-loading and frame-sharing ideas from the subsequent 0.11 source. These intermediate configurations are teaching snapshots.

https://kernel.googlesource.com/pub/scm/linux/kernel/git/nico/archive/+/refs/tags/v0.10

Our Minix shell, manual reader, manual pages, test programs and build harness were written for the teaching system. Section 9.1 reads the same disk as the previous chapter. The native developer disk in Chapter 10 carries /bin/man and /bin/probe from that disk; /usr/src/early contains their source and the associated shell and entry files.
