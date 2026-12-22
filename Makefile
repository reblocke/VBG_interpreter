.DEFAULT_GOAL := help

.PHONY: help fmt lint build-web test e2e validation verify serve clean

help:
	@echo "Targets: fmt lint test e2e validation verify serve clean"

fmt:
	uv run ruff format .

lint:
	uv run ruff check .

build-web:
	uv run python scripts/build_web.py

test: build-web
	uv run pytest -q -m "not e2e"

e2e: build-web
	uv run pytest -q -m e2e --browser chromium --tracing on --video retain-on-failure --screenshot on --output .build/e2e --junitxml .build/e2e/results.xml

validation: build-web
	uv run pytest -q tests/explorer/test_scientific_matrix.py tests/explorer/test_best_guess.py tests/explorer/test_physiology_v5.py tests/explorer/test_selection_v6.py tests/explorer/test_quality_v61.py

verify:
	uv run ruff format --check .
	$(MAKE) lint
	npm run check
	uv run python scripts/verify_pyodide_vendor.py
	$(MAKE) test
	$(MAKE) e2e

serve: build-web
	uv run python -m http.server --bind 127.0.0.1 --directory .build/web 8000

clean:
	rm -rf .build .pytest_cache .ruff_cache .playwright .playwright-artifacts test-results
