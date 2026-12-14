# Единый командный интерфейс проекта.
# На Windows используйте make из Git for Windows/MSYS2 или scripts\dev.ps1.

PYTHON ?= python

.PHONY: setup

setup:
	$(PYTHON) -m scripts.setup
