.DEFAULT_GOAL := run
DRIVER := usr/src/book/tools/checkpoint.py
AT ?= latest
ACTION ?= run
PYTHON ?= python3
JOBS ?= 1
STAGES := $(foreach path,$(wildcard usr/sys/[0-9]*-*),$(firstword $(subst -, ,$(notdir $(path)))))
CHAPTERS := $(patsubst %.0,%,$(filter %.0,$(STAGES)))
.PHONY: $(STAGES) $(CHAPTERS) image run boot test iso install-test run-installed help list where diff clean book test-all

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
book:
	@$(PYTHON) usr/src/book/tools/typeset.py
test-all:
	@$(PYTHON) usr/src/book/tools/replay.py --jobs "$(JOBS)"
