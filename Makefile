.PHONY: install test lint sample api

install:
	pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check src tests

sample:
	python -m devflow_agents.cli run --input data/sample_prd.md --input data/sample_issue.md --input data/sample_meeting.md --repo data/sample_repo --provider mock --output runs/sample

api:
	uvicorn devflow_agents.api:app --reload --port 8000
