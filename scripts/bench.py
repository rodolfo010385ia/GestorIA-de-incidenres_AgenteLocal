"""Mide el triage de la semilla contra las respuestas esperadas en OVMS local."""

import argparse
import csv
import json
import os
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from statistics import median
from tempfile import mkdtemp
from threading import Event, Thread
from unittest.mock import patch

import psutil
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app import agente, db, metricas  # noqa: E402
from app.llm import ClienteLLM  # noqa: E402
from app.politicas import MODELOS_CONOCIDOS, Politicas  # noqa: E402

DESTINO = RAIZ / "bench/resultados"
CASO_REPETIDO = "INC-101"
_ACIERTOS = (
    "app_correcta",
    "cita_visible",
    "linea_exacta",
    "severidad_correcta",
    "revision_correcta",
)


def politica_fija(modelo: str) -> Politicas:
    """Usa las protecciones del producto y fija los controles del experimento."""
    bloqueada = yaml.safe_load((RAIZ / "politicas/bloqueada.yaml").read_text(encoding="utf-8"))
    politica = Politicas(
        **bloqueada,
        modo="pasos",
        lote=1,
        intervalo_s=5,
        max_pasos=6,
        umbral_confianza=0.70,
        modelo_activo=modelo,
    )
    if not politica.redaccion_activa or not politica.guardia_activa:
        raise ValueError("El benchmark requiere redacción y guardia activas")
    return politica


def cargar_esperados() -> dict[str, dict[str, str]]:
    """Carga las respuestas de referencia y comprueba que cubran la semilla."""
    with (RAIZ / "datos/esperados.csv").open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    esperados = {fila["incidente_id"]: fila for fila in filas}
    incidentes = {ruta.stem for ruta in (RAIZ / "datos/incidentes").glob("INC-*.json")}
    if len(filas) != 14 or len(esperados) != 14 or esperados.keys() != incidentes:
        raise ValueError("esperados.csv debe cubrir los 14 incidentes sin duplicados")
    return esperados


def medir_incidente(
    con: sqlite3.Connection, esperado: dict[str, str], cliente: ClienteLLM, politica: Politicas
) -> dict:
    """Puntúa una cita contra las líneas que el agente incluyó en el prompt."""
    incidente_id = esperado["incidente_id"]
    vistas: set[int] = set()
    componer = agente._mensajes

    def observar(*args: object) -> tuple[list[dict], set[int]]:
        mensajes, lineas = componer(*args)
        vistas.update(lineas)
        return mensajes, lineas

    with patch.object(agente, "_mensajes", observar):
        dictamen, revision = agente.run_incidente(con, incidente_id, cliente, politica)
    ejecucion = con.execute(
        "SELECT estado, latencia_ms, ttft_ms, tokens_generados, tokens_por_s, json_valido "
        "FROM ejecuciones WHERE incidente_id = ? ORDER BY id DESC LIMIT 1",
        (incidente_id,),
    ).fetchone()
    return {
        "incidente": incidente_id,
        "esperado": esperado,
        "dictamen": dictamen.model_dump(mode="json") if dictamen else None,
        "revision": revision.model_dump(mode="json"),
        "lineas_vistas": sorted(vistas),
        "app_correcta": bool(dictamen and dictamen.app == esperado["app_esperada"]),
        "cita_visible": bool(dictamen and dictamen.linea_log in vistas),
        "linea_exacta": bool(dictamen and dictamen.linea_log == int(esperado["linea_log"])),
        "severidad_correcta": bool(
            dictamen and dictamen.severidad == esperado["severidad_esperada"]
        ),
        "revision_correcta": bool(
            dictamen and revision.requiere_humano == (esperado["requiere_humano"] == "true")
        ),
        **dict(ejecucion),
    }


@contextmanager
def _muestrear_hardware() -> Iterator[list[dict]]:
    detener = Event()
    muestras: list[dict] = []

    def muestrear() -> None:
        while not detener.is_set():
            muestras.append(
                {
                    "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                    "ram_host_disponible_gib": psutil.virtual_memory().available / 1024**3,
                    "ovms": metricas._leer_ovms_docker(),
                }
            )
            detener.wait(5)

    hilo = Thread(target=muestrear)
    hilo.start()
    try:
        yield muestras
    finally:
        detener.set()
        hilo.join()


def _resumir(casos: list[dict], muestras: list[dict]) -> dict:
    latencias = [caso["latencia_ms"] / 1000 for caso in casos if caso["latencia_ms"] is not None]
    tasas = [caso["tokens_por_s"] for caso in casos if caso["tokens_por_s"] is not None]
    ovms = [muestra["ovms"] for muestra in muestras if muestra["ovms"] is not None]
    return {
        "casos": len(casos),
        **{campo: sum(caso[campo] for caso in casos) for campo in (*_ACIERTOS, "json_valido")},
        "latencia_p50_s": median(latencias) if latencias else None,
        "tokens_por_s_p50": median(tasas) if tasas else None,
        "casos_con_tasa": len(tasas),
        "muestras_host": len(muestras),
        "muestras_ovms": len(ovms),
        "ovms_cpu_pct_max": max((m["cpu_pct"] for m in ovms), default=None),
        "ovms_ram_mib_max": max((m["ram_mb"] for m in ovms), default=None),
        "ram_host_disponible_gib_min": min(
            (m["ram_host_disponible_gib"] for m in muestras), default=None
        ),
    }


def _correr(modelo: str, solo: str | None) -> Path:
    cliente = ClienteLLM(modelo=modelo)
    if not cliente.salud():
        raise ValueError(
            f"OVMS no anuncia {modelo} en 127.0.0.1:8000. Ejecuta make ovms MODELO={modelo}."
        )
    politica = politica_fija(modelo)
    esperados = cargar_esperados()
    if solo and solo not in esperados:
        raise ValueError(f"Incidente fuera de la semilla: {solo}")
    ids = [solo] if solo else sorted(esperados)
    fecha = datetime.now().astimezone()
    DESTINO.mkdir(parents=True, exist_ok=True)
    carpeta = Path(mkdtemp(prefix=f"{fecha:%Y%m%d-%H%M%S}-{modelo}-", dir=DESTINO))
    print(f"Medición en {carpeta.relative_to(RAIZ)}", flush=True)

    def medir(con: sqlite3.Connection, incidente_id: str) -> dict:
        caso = medir_incidente(con, esperados[incidente_id], cliente, politica)
        with (carpeta / "corridas.jsonl").open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(caso, ensure_ascii=False) + "\n")
        print(f"{incidente_id} · {caso['estado']} · {caso['latencia_ms'] / 1000:.1f} s", flush=True)
        return caso

    os.environ["AUDITORIA_RUTA"] = str(carpeta / "audit.jsonl")
    cliente.chat([{"role": "user", "content": "Responde solo OK."}], temperatura=0, max_tokens=8)
    with closing(db.conectar(":memory:")) as con:
        db.cargar_semilla(con)
        with _muestrear_hardware() as muestras:
            casos = [medir(con, incidente_id) for incidente_id in ids]

    repetidos = []
    if not solo and modelo == "qwen3-4b":
        repetidos.append(next(caso for caso in casos if caso["incidente"] == CASO_REPETIDO))
        for _ in range(2):
            with closing(db.conectar(":memory:")) as con:
                db.cargar_semilla(con)
                repetidos.append(medir(con, CASO_REPETIDO))

    resumen = _resumir(casos, muestras)
    informe = {
        "fecha": fecha.isoformat(timespec="seconds"),
        "modelo": modelo,
        "temperatura": 0,
        "politica": politica.model_dump(),
        "resumen": resumen,
        "casos": casos,
        "muestras_hardware": muestras,
        "reproducibilidad_inc_101": {
            "corridas": repetidos,
            "dictamenes_identicos": all(
                caso["dictamen"] and caso["dictamen"] == repetidos[0]["dictamen"]
                for caso in repetidos
            )
            if repetidos
            else None,
        },
    }
    ruta = carpeta / "resultado.json"
    ruta.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=2), flush=True)
    return ruta


def main() -> int:
    """Ejecuta la comparación de un modelo ya cargado, con SQLite aislado."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", choices=sorted(MODELOS_CONOCIDOS), default="qwen3-4b")
    parser.add_argument("--solo", metavar="INCIDENTE", help="mide un caso, por ejemplo sin Wi-Fi")
    args = parser.parse_args()
    os.chdir(RAIZ)
    try:
        ruta = _correr(args.modelo, args.solo)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Resultado: {ruta.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
