.PHONY: help install test test-cov lint format typecheck check clean seed demo

help:
	@echo "Common targets:"
	@echo "  make install     Install package + dev dependencies"
	@echo "  make test        Run unit tests"
	@echo "  make test-cov    Run tests with coverage report"
	@echo "  make lint        Run ruff"
	@echo "  make format      Auto-format with ruff"
	@echo "  make typecheck   Run mypy"
	@echo "  make check       Run lint + typecheck + tests"
	@echo "  make seed        Seed sandbox with the calculator scenario"
	@echo "  make demo        Seed sandbox and run the coding agent"
	@echo "  make clean       Remove caches and generated artifacts"

install:
	pip install -e ".[dev]"

test:
	pytest

test-cov:
	pytest --cov --cov-report=term-missing --cov-report=html

lint:
	ruff check .

format:
	ruff format .
	ruff check --fix .

typecheck:
	mypy agent_harness

check: lint typecheck test

seed:
	python scripts/seed_sandbox.py --scenario calculator --clear

demo: seed
	python examples/coding_agent.py "Fix the failing tests in test_calculator.py"

clean:
	rm -rf build/ dist/ *.egg-info
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage coverage.xml
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
