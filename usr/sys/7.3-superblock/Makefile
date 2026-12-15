CC = gcc
NASM = nasm
CFLAGS = -m32 -march=i386 -Os -ffreestanding -fno-pie -fno-pic -fno-stack-protector -fno-asynchronous-unwind-tables -fno-builtin -Iinclude -Ikernel -Idrivers
C_SOURCES = $(wildcard kernel/*.c drivers/*.c)
EXTRA_OBJECTS = build/user-image.o
OBJECTS = build/entry.o $(patsubst %.c,build/%.o,$(C_SOURCES)) $(EXTRA_OBJECTS)

.PHONY: image clean run
image: build/os.img build/root.img
build/root.img: rootfs/native/rootfs.py $(wildcard rootfs/user/* rootfs/files/*)
	python3 rootfs/native/rootfs.py build
clean:
	rm -rf build

build/%.o: %.c $(wildcard include/*.h kernel/*.h drivers/*.h)
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c $< -o $@
build/entry.o: kernel/entry32.asm
	@mkdir -p build
	$(NASM) -f elf32 $< -o $@
build/user.bin: user/init.asm
	@mkdir -p build
	$(NASM) -f bin $< -o $@
build/user-image.o: build/user.bin
	objcopy -I binary -O elf32-i386 -B i386 $< $@
build/kernel.elf: $(OBJECTS) linker.ld
	ld -m elf_i386 -T linker.ld -o $@ $(OBJECTS)
build/kernel.bin: build/kernel.elf
	objcopy -O binary $< $@
build/boot.bin: build/kernel.bin boot/boot.asm boot/gdt.asm boot/interrupt16.asm
	$(NASM) -DSECTORS=$$(( ($$(wc -c < $<) + 511) / 512 )) -f bin boot/boot.asm -o $@
build/os.img: build/boot.bin build/kernel.bin
	cat build/boot.bin build/kernel.bin > $@
	truncate -s 4M $@


.DEFAULT_GOAL := run
.PHONY: run test
run: image
	python3 test.py --run
test: image
	python3 test.py

.PHONY: efi-image efi-run efi-test
efi-image:
	$(MAKE) -C efi .build/efi/BOOTX64.EFI
	mkdir -p build/esp/EFI/BOOT
	cp efi/.build/efi/BOOTX64.EFI build/esp/EFI/BOOT/
efi-run: efi-image
	python3 efi-test.py --run
efi-test: efi-image
	python3 efi-test.py
