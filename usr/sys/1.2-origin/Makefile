.DEFAULT_GOAL := run
NASM ?= nasm
QEMU ?= qemu-system-i386
.PHONY: image run clean
image: build/os.img

build:
	mkdir -p $@

build/boot.bin: jasonwnix.asm book-read-low.inc $(wildcard boot/*.asm) $(wildcard *-interrupts.asm gdt.asm) | build
	$(NASM) -f bin -o $@ $<
build/kernel.bin: stagetwo.asm $(wildcard cursor.asm) | build
	$(NASM) -f bin -o $@ $<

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
