PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: build test check serve release
build:
	$(PYTHON) -m tools._shared.site

test:
	$(PYTHON) -m unittest discover -s tests

check: test build
	$(PYTHON) -m maintainer.check_links

serve: build
	$(PYTHON) -m http.server --bind 127.0.0.1 --directory dist 8000

release: test
	$(PYTHON) -m maintainer.release
