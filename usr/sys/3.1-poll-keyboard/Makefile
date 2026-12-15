.DEFAULT_GOAL := run
NASM ?= nasm
QEMU ?= qemu-system-i386
.PHONY: image run clean
image: build/os.img

build:
	mkdir -p $@

build/boot.bin: boot.asm $(wildcard boot/*.asm) $(wildcard *-interrupts.asm gdt.asm) | build
	$(NASM) -f bin -o $@ $<
build/entry.o: protectedmode.asm $(wildcard *.asm) | build
	$(NASM) -f elf32 -o $@ $<
build/%.o: %.c $(wildcard *.h) | build
	$(CC) -m32 -std=gnu11 -fgnu89-inline -march=i386 -ffreestanding -fno-pie -fno-stack-protector -fcommon -fno-asynchronous-unwind-tables -I. -c $< -o $@
build/kernel.bin: build/entry.o build/keyboard.o build/kmain.o build/string.o build/terminal.o layout.ld
	$(LD) -m elf_i386 -T layout.ld -o $@ $(filter %.o,$^)

build/os.img: build/boot.bin build/kernel.bin
	cat $^ > $@
	truncate -s 4194304 $@


clean:
	rm -rf build

.PHONY: run test
run: image
	python3 test.py --run
test: image
	python3 test.py
