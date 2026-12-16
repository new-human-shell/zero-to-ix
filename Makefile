.DEFAULT_GOAL := run
TOOLS := usr/src/book/tools
DRIVER := $(TOOLS)/checkpoint.py
AT ?= latest
ACTION ?= run
PYTHON ?= python3
JOBS ?= 1
STAGES := $(foreach path,$(wildcard usr/sys/[0-9]*-*),$(firstword $(subst -, ,$(notdir $(path)))))
CHAPTERS := $(patsubst %.0,%,$(filter %.0,$(STAGES)))
.PHONY: $(STAGES) $(CHAPTERS) image run boot test iso install-test run-installed help list where diff clean test-all
.PHONY: book first-book boot-book boot-book2 boot-book3 test-book

$(STAGES) $(CHAPTERS):
	@$(PYTHON) $(DRIVER) $(ACTION) "$@"
image run test iso install-test run-installed:
	@$(PYTHON) $(DRIVER) "$@" "$(AT)"
boot:
	@$(PYTHON) $(DRIVER) run "$(AT)"
list help:
	@$(PYTHON) $(DRIVER) "$@"
where:
	@$(PYTHON) $(DRIVER) where "$(AT)"
diff:
	@$(PYTHON) $(DRIVER) diff "$(AT)" $(if $(FROM),--from "$(FROM)")
clean:
	@$(PYTHON) $(DRIVER) clean "$(AT)"
first-book:
	@$(PYTHON) $(TOOLS)/typeset.py
	@$(PYTHON) -B $(TOOLS)/bind.py first
book: first-book
	@$(PYTHON) $(DRIVER) iso latest
	@$(PYTHON) -B $(TOOLS)/bind.py ix
boot-book:
	# the pdf is also boot sector, using the
	# file format polyglot trick from PoC||GTFO
	qemu-system-x86_64 -drive file=zero-to-ix.pdf
boot-book2:
	@qemu-system-x86_64 -cpu max -m 2G -nographic -no-reboot \
		-drive file=zero-to-ix.pdf,if=virtio,format=raw,readonly=on
boot-book3: book
	@$(PYTHON) -B $(TOOLS)/disk.py
test-book: book
	@$(PYTHON) -B $(TOOLS)/test-book.py
test-all:
	@$(PYTHON) $(TOOLS)/replay.py --jobs "$(JOBS)"
