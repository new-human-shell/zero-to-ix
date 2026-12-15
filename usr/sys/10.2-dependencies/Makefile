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
build/devel.img: build/manual/root.img tools/manual.py $(shell find user tools/labtools -type f)
	python3 tools/labtools/prepare.py $@ user
image: build/kernel/os.img build/devel.img

build/manual/root.img: $(shell find rootfs -type f)
	python3 rootfs/native/rootfs.py build/manual
