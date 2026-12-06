# Thin wrappers around the commands CI runs. GNU Make is optional; CI invokes
# the same commands directly.
PYTHON ?= python
CMAKE ?= cmake
CTEST ?= ctest
BUILD_DIR ?= build

.PHONY: validate test lint evals examples

validate:
	$(PYTHON) -m compileall -q scripts tests
	$(PYTHON) scripts/validate_skill.py
	$(PYTHON) scripts/validate_offsets.py

test:
	$(PYTHON) -m unittest discover -s tests -v

lint:
	ruff check scripts tests
	ruff format --check scripts tests
	pre-commit run --all-files
	mypy scripts tests

evals:
	$(PYTHON) scripts/run_evals.py --dry-run

examples:
	$(CMAKE) -S examples/w2s -B $(BUILD_DIR)
	$(CMAKE) --build $(BUILD_DIR) --config Release
	$(CTEST) --test-dir $(BUILD_DIR) --output-on-failure -C Release
