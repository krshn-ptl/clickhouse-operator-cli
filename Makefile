.PHONY: install install-dev test lint format type-check clean

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest tests/ -v --cov=ch_operator --cov-report=term-missing

lint:
	flake8 ch_operator tests
	mypy ch_operator

format:
	black ch_operator tests
	isort ch_operator tests

type-check:
	mypy ch_operator

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} +
	rm -rf .pytest_cache .coverage htmlcov .mypy_cache

