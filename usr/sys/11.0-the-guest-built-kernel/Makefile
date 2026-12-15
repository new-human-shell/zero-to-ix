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
WITNESS ?=
TOKEN = $(if $(WITNESS),--witness $(WITNESS))
build/devel.img: build/manual/root.img tools/manual.py $(KFILES) tools/selfhost.py $(shell find tools/labtools -type f)
	@mkdir -p build
	@set -eu; disk=$$(python3 tools/labtools/seed.py); tmp=$$(mktemp -d build/prepare.XXXXXX); \
	    trap 'rm -rf "$$tmp"' EXIT; \
	    python3 tools/selfhost.py --prepare "$$tmp/root.img" --source linux --disk "$$disk" $(TOKEN); \
	    mv "$$tmp/root.img" "$@"
image: build/kernel/os.img build/devel.img
.PHONY: selfhost
selfhost: build/kernel/os.img build/manual/root.img
	@set -eu; disk=$$(python3 tools/labtools/seed.py); \
	    python3 tools/selfhost.py --seed $< --source linux --disk "$$disk" --out build/selfhost $(TOKEN)

build/manual/root.img: $(shell find rootfs -type f)
	python3 rootfs/native/rootfs.py build/manual
