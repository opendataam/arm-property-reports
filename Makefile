VENV ?= .venv
ifeq ($(OS),Windows_NT)
VENV_BIN := $(VENV)/Scripts
PYTHON_BOOT ?= python
EXE := .exe
else
VENV_BIN := $(VENV)/bin
PYTHON_BOOT ?= python3
EXE :=
endif
VENV_PY := $(VENV_BIN)/python$(EXE)
PY ?= $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(PYTHON_BOOT))
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_property_reports

.PHONY: help install lock all catalog fetch setup-ocr extract build build-final translate docs notebooks-generate notebook lab snapshot decompress qc lint test clean

help:
	@echo "make install   recreate $(VENV) and install locked dependencies"
	@echo "make lab       open JupyterLab on Windows or WSL (LAB_ARGS=--no-browser is optional)"
	@echo "make lock      update uv.lock and requirements.lock after dependency changes"
	@echo "make catalog   collect the Armenian, English and Russian source pages"
	@echo "make fetch     download every catalogued report PDF"
	@echo "make setup-ocr install local Armenian and English Tesseract models"
	@echo "make extract   OCR pages and extract tables (WORKERS=4)"
	@echo "make build     rebuild DuckDB from the local extraction cache"
	@echo "make translate complete the persistent hy/en/ru translation memory"
	@echo "make docs      generate inventories and data dictionaries"
	@echo "make notebook  execute docs/{en,hy,ru}/examples.ipynb"
	@echo "make snapshot  export Parquet and a compressed DuckDB snapshot"
	@echo "make qc        show database quality checks"
	@echo "make lint      run ruff"
	@echo "make test      run regression tests"
	@echo "make clean     remove the working DuckDB database"

all: catalog fetch setup-ocr extract build translate build-final docs notebooks-generate notebook snapshot qc

install:
	rm -rf "$(VENV)"
ifdef UV
	$(UV) venv --python 3.12 "$(VENV)"
	UV_PROJECT_ENVIRONMENT="$(VENV)" $(UV) sync --frozen --python 3.12 --extra dev --extra notebook
else
	$(PYTHON_BOOT) -m venv "$(VENV)"
	"$(VENV_PY)" -m pip install -r requirements.lock
	"$(VENV_PY)" -m pip install --no-deps -e .
endif

lock:
ifndef UV
	$(error make lock requires uv)
endif
	$(UV) lock
	$(UV) export --frozen --format requirements-txt --no-hashes --no-install-project --extra dev --extra notebook --output-file requirements.lock

catalog:
	$(RUN) catalog

fetch:
	$(RUN) fetch

setup-ocr:
	$(RUN) setup-ocr

WORKERS ?= 4
FORCE ?= 0
FORCE_FLAG := $(if $(filter 1 yes true,$(FORCE)),--force,)
extract:
	$(RUN) extract --workers $(WORKERS) $(FORCE_FLAG)

build:
	$(RUN) build

build-final:
	$(RUN) build --strict-translations

OFFLINE ?= 0
OFFLINE_FLAG := $(if $(filter 1 yes true,$(OFFLINE)),--offline,)
translate:
	$(RUN) translate $(OFFLINE_FLAG)

docs:
	$(RUN) docs

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

NOTEBOOK_LANG := $(if $(filter en hy ru,$(LANG)),$(LANG),en)
LAB_ARGS ?=
lab:
	@if [ ! -x "$(VENV_PY)" ]; then $(MAKE) install; fi
	"$(VENV_PY)" -m nbformat.sign docs/$(NOTEBOOK_LANG)/examples.ipynb
	"$(VENV_PY)" scripts/run_lab.py --config scripts/jupyter_lab_config.py $(LAB_ARGS) docs/$(NOTEBOOK_LANG)/examples.ipynb

snapshot:
	$(RUN) snapshot

decompress:
	$(RUN) decompress

qc:
	$(RUN) qc

lint:
	$(PY) -m ruff check src scripts tests

test:
	$(PY) -m unittest discover -s tests -v

clean:
	rm -f data/arm_property_reports.duckdb data/*.building.duckdb data/*.duckdb.wal
