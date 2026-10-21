SHELL := /bin/bash

.PHONY: install

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

install:
	@test -x "$(PYTHON)" || python3 -m venv "$(VENV)"
	"$(PIP)" install -r requirements.txt
