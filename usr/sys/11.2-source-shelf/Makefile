.DEFAULT_GOAL := run
ZERO_ROOT ?= $(shell git rev-parse --show-toplevel)
ZERO_WORK ?= $(CURDIR)/build
include machine.mk
.PHONY: run test image
run test image:
	@cmp logos "$(ZERO_ROOT)/usr/src/ix/port/logos"
	python3 "$(ZERO_ROOT)/usr/src/ix/compose.py" $@ --out "$(ZERO_WORK)/guest" $(SOURCE_OPTION)
