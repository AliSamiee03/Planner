PYTHON ?= /usr/bin/python3
VERSION := 1.1.0

.PHONY: run test compile install uninstall dist clean

run:
	$(PYTHON) -m planner

test:
	$(PYTHON) -m unittest -v

compile:
	$(PYTHON) -m compileall -q planner tests

install:
	./install.sh

uninstall:
	./uninstall.sh

dist:
	mkdir -p dist
	tar --exclude='__pycache__' --exclude='*.pyc' \
		-czf dist/planner-$(VERSION)-linux.tar.gz \
		planner tests install.sh uninstall.sh Makefile README.md

clean:
	find planner tests -type d -name '__pycache__' -prune -exec rm -rf {} +
	rm -rf dist
