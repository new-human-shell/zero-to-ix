.DEFAULT_GOAL := run
.PHONY: image run test clean
KFILES := $(shell find linux -type f)
HOST := build/toolchain
$(HOST).ready: tools/toolchain.py tools/inputs.py
	python3 tools/toolchain.py $(HOST)
	touch $@
build/kernel/os.img: $(KFILES) tools/build.py tools/link.ld $(HOST).ready
	python3 tools/build.py linux $(HOST) build/kernel
run: image
	python3 tools/qemu.py --run
test: image
	python3 tools/qemu.py
clean:
	rm -rf build
build/root.img: $(shell find rootfs -type f) tools/add-pages.py tools/labtools/minix.py
	python3 rootfs/native/rootfs.py build
	python3 tools/add-pages.py $@ rootfs/pages.asm
image: build/kernel/os.img build/root.img
