PYTHON ?= python
FLASK_APP ?= app.py
FILE ?= examples/students.csv
API_URL ?= http://localhost:8000

.PHONY: build install run test migrate migration lint import-students export-students import-and-export sync-students

build: install lint

install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) -m flask --app $(FLASK_APP) run --host=0.0.0.0 --port=8000

test:
	$(PYTHON) -m pytest -q

migrate:
	$(PYTHON) -m flask --app $(FLASK_APP) db upgrade

migration:
	$(PYTHON) -m flask --app $(FLASK_APP) db migrate -m "$(m)"

lint:
	PYTHONPYCACHEPREFIX="$(CURDIR)/.pycache" $(PYTHON) -m compileall -q app.py app

import-students:
	$(PYTHON) -m scripts.import_students "$(FILE)" --url "$(API_URL)"

export-students:
	$(PYTHON) -m scripts.export_students "$(FILE)" --url "$(API_URL)"

import-and-export: import-students
	$(PYTHON) -m scripts.export_students "$(FILE)" --url "$(API_URL)"

sync-students: export-students
