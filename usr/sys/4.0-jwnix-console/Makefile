.DEFAULT_GOAL := run
CC = gcc
NASM = nasm
LD = ld
OBJCOPY = objcopy
CFLAGS = -m32 -march=i386 -std=gnu11 -O0 -ffreestanding -fno-pic -fno-pie -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -Iinclude -Ikernel -Idrivers
OBJECTS = build/kernel/entry32.o build/kernel/main.o build/kernel/stdlib.o build/kernel/terminal.o build/drivers/keyboard.o build/drivers/pic.o
HEADERS = $(wildcard include/*.h kernel/*.h drivers/*.h)
.PHONY: image clean run
image: build/os.img

build/boot.bin: boot/boot.asm boot/gdt.asm boot/interrupt16.asm
	@mkdir -p $(@D)
	$(NASM) -f bin -o $@ $<

build/kernel/entry32.o: kernel/entry32.asm
	@mkdir -p $(@D)
	$(NASM) -f elf32 -o $@ $<

build/%.o: %.c $(HEADERS)
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c -o $@ $<

build/kernel.elf: $(OBJECTS) linker.ld
	$(LD) -m elf_i386 -T linker.ld -o $@ $(OBJECTS)

build/kernel.bin: build/kernel.elf
	$(OBJCOPY) -O binary $< $@

build/os.img: build/boot.bin build/kernel.bin
	@test "$$(wc -c < build/boot.bin)" -eq 2048
	@test "$$(wc -c < build/kernel.bin)" -le 10240
	cat $^ > $@
	truncate -s 1M $@


clean:
	rm -rf build/

.PHONY: run test
run: image
	python3 test.py --run
test: image
	python3 test.py

.PHONY: efi-image efi-run efi-test
test: efi-test
efi-image:
	$(MAKE) -C efi .build/efi/BOOTX64.EFI
	mkdir -p build/esp/EFI/BOOT
	cp efi/.build/efi/BOOTX64.EFI build/esp/EFI/BOOT/
efi-run: efi-image
	python3 efi-test.py --run
efi-test: efi-image
	python3 efi-test.py
