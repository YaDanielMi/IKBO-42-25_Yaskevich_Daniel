PYTHON ?= python3
OUT ?= out.json
export PYTHONPATH := src

.PHONY: test run
test:
	$(PYTHON) -m unittest discover -s tests

run:
	$(PYTHON) -m confgen -o $(OUT)
