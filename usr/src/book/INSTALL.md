# Install ιχ

This snapshot targets x86-64 UEFI with Secure Boot disabled. The reference Linux 7.3.8-ix image contains its EFI stub, GPT reader, ext4, FAT, SATA AHCI, NVMe, USB storage and virtio block drivers. On the test bench the ISO boots as an xHCI USB device, and the installed system boots from both emulated NVMe and virtio disks. Turing's /boot listing identifies its systemd-boot layout. Its storage controller, video card and wireless chipset need confirmation on the actual machine.

Run make iso at the top of the checkout. Its output is usr/obj/ix.iso. To use your own prebuilt x86-64 Linux image, give the build KERNEL_IMAGE=/absolute/path/to/bzImage. Include EFI_STUB, DEVTMPFS, GPT, console, storage, loop, ISO9660, SquashFS with zstd, ext4 and FAT drivers in the kernel. The release configuration under usr/sys/linux/kernel/terminal.config is a working example. The normal make target uses the bundled reference binary. Linux source lives in the installed guest under /usr/sys/linux. Read /usr/src/SHA256SUMS to identify every shipped source archive.

## From the ISO to the live shell

Write the image to a spare USB stick. On Linux, use lsblk -o NAME,MODEL,SIZE,TYPE,MOUNTPOINTS to identify the **whole stick** and unmount its filesystems. With USB_DEVICE set to its correct whole-device path, this command overwrites the stick:

    sudo dd if=usr/obj/ix.iso of="$USB_DEVICE" bs=4M conv=fsync status=progress

Select the USB device in the machine's UEFI boot menu. During the four-second Limine countdown, press an arrow key and select **Install ix (keyboard)** for a local monitor. **Install ix (serial)** is the unattended QEMU choice. Check /payload/etc/ix-ports and /sys/class/block at the live prompt. Disk names in the examples below belong to the test machines.

## Share Turing's existing systemd-boot ESP

Prepare a separate empty ext4 partition for the new root. In the live installer, identify that partition and the existing FAT EFI System Partition by reading blkid output. Keep both unmounted. For example, a machine with the ESP on partition 1 and an empty ext4 on partition 4 would run:

    ix-install share /dev/nvme0n1p4 /dev/nvme0n1p1

Read the root and ESP identities in xp's plan. Type the requested root device path to install. Existing data on the ext4 target causes a refusal. The shared mode adds a new EFI/ix directory and loader/entries/ix.conf. Existing ix paths cause a refusal. NixOS and wnix entries, EFI/BOOT/BOOTX64.EFI, the existing systemd-boot executable, the default selection and loader.conf keep their contents.

The Type 1 entry is titled **ιχ**. Its linux directive points straight at /EFI/ix/linux, an x86-64 EFI-stub kernel. Its options contain the GPT partition UUID of the installed ext4 root. Linux starts /etc/ix-start, which locates the ESP from its recorded GPT UUID, mounts it at /boot and starts the ix /init. The root contains the original upstream twelve ports alongside /usr/src and /usr/sys.

When INSTALLED-ON-DISK appears, type poweroff -f, remove the stick and select **ιχ** from the existing systemd-boot menu. Hold Space at firmware handoff if the menu is normally hidden. The edition targets direct ext4 root mounting. A LUKS root needs an early userspace unlock step. The EFI boot path uses unsigned binaries.

## Use a genuinely blank disk

    ix-install blank /dev/vda

The installer checks for a blank, unpartitioned disk of at least 2 GiB. It prompts for its whole device path, creates GPT, a 128 MiB FAT ESP and an ext4 root, then asks for the new root path. This route installs systemd-boot at the removable-media fallback path and makes ιχ the default.

For a disposable test, use make install-test at the release checkpoint. This keeps usr/obj/installed.raw. Then run make run-installed. To use Codex interactively, configure your network and run codex login --device-auth with your own account. The automated CLI test uses a local Responses fixture and requires no credentials.

## Source record

The installer begins with the ix project and its xp minimal installer at revision 99fbb6deedf8f4511c68f85643ebcc5a3e41bf6b. See /src/ix/src/sys/xp and the bundled /usr/src/xp archive. Its plan validates partitions and observes the namespace; its installation copies the root and writes an initial EFI entry. The teaching wrapper changes its own fresh ix.conf to the Boot Loader Specification Type 1 linux form. The live ISO uses Limine v12.11.3 (its pinned distribution includes its license). The installed machines run Debian's systemd-bootx64.efi from systemd-boot-efi 257.13-1~deb13u1, package SHA-256 390ecdcef9bbb753f51bb6d8f696bdae2f1dbedde7239c49ccb2512f137a8933. The accompanying copyright record covers that binary.

- https://uapi-group.org/specifications/specs/boot_loader_specification/
- https://www.freedesktop.org/software/systemd/man/latest/systemd-boot.html
- https://github.com/new-human-shell/xp/tree/99fbb6deedf8f4511c68f85643ebcc5a3e41bf6b
- https://github.com/Limine-Bootloader/Limine/releases/tag/v12.11.3
- https://deb.debian.org/debian/pool/main/s/systemd/systemd-boot-efi_257.13-1~deb13u1_amd64.deb
