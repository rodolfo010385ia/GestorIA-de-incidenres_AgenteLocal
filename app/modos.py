"""Modos de trabajo síncronos sobre la cola local de incidentes."""

import fcntl
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app import db
from app.agente import run_incidente
from app.esquemas import Modo
from app.llm import ClienteLLM
from app.politicas import Politicas


@contextmanager
def _cola_exclusiva(con: sqlite3.Connection) -> Iterator[None]:
    ruta = con.execute("SELECT file FROM pragma_database_list WHERE name = 'main'").fetchone()[0]
    if not ruta:
        # La base en memoria de db.conectar pertenece a una sola conexión.
        yield
        return

    base = Path(ruta).resolve()
    # El sistema libera el bloqueo al cerrar el archivo o al terminar el proceso.
    # Conserva el archivo auxiliar para que todos los modos bloqueen el mismo inodo.
    with base.with_name(f"{base.name}-modos.lock").open("ab") as archivo:
        fcntl.flock(archivo, fcntl.LOCK_EX)
        yield


def _procesar(
    con: sqlite3.Connection,
    cliente: ClienteLLM,
    politicas: Politicas,
    modo: Modo,
    limite: int | None = None,
    detener: threading.Event | None = None,
) -> list[str]:
    procesados: list[str] = []
    # La recuperación también modifica la cola. Debe esperar a que el modo anterior termine.
    with _cola_exclusiva(con):
        db.recuperar_en_analisis(con)
        while limite is None or len(procesados) < limite:
            inc = db.siguiente_nuevo(con)
            if inc is None or (detener is not None and detener.is_set()):
                break
            # run_incidente toma el caso con la transición condicional Nuevo -> En análisis.
            run_incidente(con, inc.id, cliente, politicas, modo=modo)
            procesados.append(inc.id)
    return procesados


def un_paso(con, cliente, politicas) -> str | None:
    """Procesa el siguiente incidente nuevo y devuelve su identificador."""
    procesados = _procesar(con, cliente, politicas, "pasos", limite=1)
    return procesados[0] if procesados else None


def un_intervalo(con, cliente, politicas) -> list[str]:
    """Procesa un lote de hasta politicas.lote casos. El llamador programa el intervalo."""
    return _procesar(con, cliente, politicas, "intervalos", limite=politicas.lote)


def piloto(con, cliente, politicas, detener: threading.Event) -> list[str]:
    """Vacía la cola o se detiene después de concluir el incidente en curso."""
    return _procesar(con, cliente, politicas, "piloto", detener=detener)
