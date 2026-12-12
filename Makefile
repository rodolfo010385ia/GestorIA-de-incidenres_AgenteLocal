.PHONY: setup check datos ovms tablero bench

setup:
	python3.12 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt

check:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/pytest -q

datos:
	.venv/bin/python scripts/cargar_datos.py

ovms:
	scripts/iniciar_ovms.sh $(MODELO)

tablero:
	scripts/iniciar_tablero.sh

bench:
	.venv/bin/pytest -q pruebas/test_casos.py
	.venv/bin/python scripts/bench.py $(if $(MODELO),--modelo $(MODELO)) $(BENCH_ARGS)
