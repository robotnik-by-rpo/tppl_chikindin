.PHONY: socat client 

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
	$(PYTHON) -m pytest glow/tests/test_glow.py --cov=glow --cov-report=term-missing --cov-branch

run: $(PYTHON)
	$(PYTHON) glow/main.py "${FILE}"

run-device:
	$(PYTHON) glow/main.py 	"$(FILE)" --mode device --port "$(PORT)"

run-sim:
	$(PYTHON) glow/main.py "$(FILE)"  --mode sim

sim:
	$(PYTHON) simulator.py "$(PORT)"

socat:
	socat -d -d PTY,raw,echo=0 PTY,raw,echo=0

client:
	$(PYTHON) client.py "$(PORT)"