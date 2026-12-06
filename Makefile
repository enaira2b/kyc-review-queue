PY ?= python3

all:
	$(PY) generate_data.py
	$(PY) build_workbook.py
	$(PY) -m pytest -q
