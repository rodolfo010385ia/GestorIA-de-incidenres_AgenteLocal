"""Crea `estado.db` y carga los datos sintéticos de `datos/` (make datos).

Es idempotente: correrlo otra vez no duplica filas ni pisa el estado de los incidentes.
Con `--reiniciar` borra la base primero y empieza de cero.
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app import db  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ruta", default="estado.db", help="archivo SQLite (estado.db)")
    parser.add_argument("--datos", default="datos", help="carpeta con los datos sintéticos")
    parser.add_argument("--reiniciar", action="store_true", help="borra la base antes de cargar")
    args = parser.parse_args(argv)

    if args.reiniciar:
        for sufijo in ("", "-wal", "-shm"):
            Path(args.ruta + sufijo).unlink(missing_ok=True)

    con = db.conectar(args.ruta)
    try:
        filas = db.cargar_semilla(con, args.datos)
        nuevos = db.kpis(con)["por_estado"]["Nuevo"]
    finally:
        con.close()

    print(f"{args.ruta} listo:")
    for tabla, cantidad in filas.items():
        print(f"  {tabla}: {cantidad}")
    print(f"  incidentes en Nuevo: {nuevos}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
