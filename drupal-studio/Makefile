.PHONY: all test lint test-lint security build probe clean

all: test

lint:
	python3 scripts/lint_pack.py

test-lint:
	python3 scripts/lint_pack.py --test

security:
	python3 tests/test_security_regressions.py

build:
	bash mcp/build.sh

probe:
	python3 mcp/probe.py

test:
	bash scripts/test_all.sh

clean:
	find . -name "__pycache__" -type d -exec rm -rf {} +
	rm -rf .agents/data/eval_reports
