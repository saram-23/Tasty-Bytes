VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn

HOST ?= 127.0.0.1
PORT ?= 8000

.DEFAULT_GOAL := help

.PHONY: help venv install run dev test clean

help:
	@echo "Available targets:"
	@echo "  make run      - Start the FastAPI app with uvicorn ($(HOST):$(PORT))"
	@echo "  make dev      - Start the FastAPI app with auto-reload ($(HOST):$(PORT))"
	@echo "  make test     - Run unit tests"
	@echo "  make venv     - Create $(VENV) if it does not exist"
	@echo "  make install  - Install core dependencies into $(VENV)"
	@echo "  make clean    - Remove Python cache directories"

venv:
	@test -d $(VENV) || python3 -m venv $(VENV)

install: venv
	$(PIP) install fastapi uvicorn jinja2 python-multipart

run:
	$(UVICORN) app:app --host $(HOST) --port $(PORT)

dev:
	$(UVICORN) app:app --host $(HOST) --port $(PORT) --reload

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	find . -type d -name "__pycache__" -not -path "./$(VENV)/*" -exec rm -rf {} +
