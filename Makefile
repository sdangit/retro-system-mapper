PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: build test release
build:
	$(PYTHON) -m tools._shared.site

test:
	$(PYTHON) -m unittest discover -s tests

release: test
	$(PYTHON) -m maintainer.release
