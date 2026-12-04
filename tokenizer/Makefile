VENV = .venv

ifeq ($(OS),Windows_NT)
    PYTHON = $(VENV)\Scripts\python.exe
    PIP    = $(VENV)\Scripts\pip.exe
    VENV_PY = python
else
    PYTHON = $(VENV)/bin/python
    PIP    = $(VENV)/bin/pip
    VENV_PY = python3
endif

$(PYTHON):
	$(VENV_PY) -m venv $(VENV)

venv: $(PYTHON)

test-install: $(PYTHON)
	$(PIP) install pytest pytest-cov

test-cor: $(PYTHON) test-install
	$(PYTHON) -m pytest plib/tests/test_tokenizer.py \
		--cov=plib.main --cov-report=term-missing --cov-branch

run: $(PYTHON)
	$(PYTHON) plib/plib/main.py "${FILE}"

help: $(PYTHON)
	$(PYTHON) plib/plib/main.py -h