PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
PY_SOURCES := tools maintainer tests
COVERAGE_DIR := .cache/coverage

.PHONY: build test browser-test lint format format-check coverage check serve release
build:
	$(PYTHON) -m tools._shared.site

test:
	$(PYTHON) -m unittest discover -s tests
	node --test tests/*.test.cjs

browser-test: build
	npm run test:browser

lint:
	$(PYTHON) -m ruff check $(PY_SOURCES)
	npm run lint

format:
	$(PYTHON) -m ruff format $(PY_SOURCES)
	npm run format

format-check:
	$(PYTHON) -m ruff format --check $(PY_SOURCES)
	npm run format:check

coverage:
	mkdir -p $(COVERAGE_DIR)/python
	$(PYTHON) -m coverage erase
	PYTHON="$(PYTHON)" node --test --experimental-test-coverage --test-coverage-include-all \
		--test-coverage-include='web/*.js' --test-reporter=spec --test-reporter-destination=stdout \
		--test-reporter=lcov --test-reporter-destination=$(COVERAGE_DIR)/web.lcov \
		tests/*.test.cjs tests/python-suite.cjs
	$(PYTHON) -m coverage combine
	$(PYTHON) -m coverage report
	$(PYTHON) -m coverage html -d $(COVERAGE_DIR)/python/html

check: lint format-check coverage build
	$(PYTHON) -m maintainer.check_links

serve: build
	$(PYTHON) -m http.server --bind 127.0.0.1 --directory dist 8000

release: test
	$(PYTHON) -m maintainer.release
