"""Log de auditoría estructurado en JSON Lines hacia logs/audit.jsonl."""

import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import cargar_config
from app.redaccion import redactar

_CAMPOS_PROPIOS = ("incidente_id", "ejecucion_id", "modelo")
_LOCK = threading.Lock()
_LOG = logging.getLogger("gestor.auditoria")
_LOG.propagate = False
_LOG.setLevel(logging.INFO)


class _FormateadorJSON(logging.Formatter):
    """Emite una línea JSON por registro de auditoría."""

    def format(self, record: logging.LogRecord) -> str:
        payload = getattr(record, "audit_payload", None)
        if isinstance(payload, dict):
            return json.dumps(payload, ensure_ascii=False, default=str)
        return json.dumps(
            {
                "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                "evento": "log",
                "incidente_id": None,
                "ejecucion_id": None,
                "modelo": None,
                "datos": {"mensaje": record.getMessage()},
            },
            ensure_ascii=False,
            default=str,
        )


def _ruta_auditoria() -> Path:
    return Path(cargar_config()["AUDITORIA_RUTA"])


def _asegurar_handler(ruta: Path) -> None:
    """Apunta el FileHandler al archivo vigente (soporta cambios de cwd en pruebas)."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    destino = str(ruta.resolve())
    for handler in list(_LOG.handlers):
        if isinstance(handler, logging.FileHandler) and handler.baseFilename == destino:
            return
        _LOG.removeHandler(handler)
        handler.close()

    handler = logging.FileHandler(destino, encoding="utf-8")
    handler.setFormatter(_FormateadorJSON())
    _LOG.addHandler(handler)


def _redactar_datos(datos: dict[str, Any]) -> dict[str, Any]:
    """Serializa y redacta secretos antes de escribir en la auditoría."""
    if not datos:
        return {}
    texto, _ = redactar(json.dumps(datos, ensure_ascii=False, default=str))
    try:
        resultado = json.loads(texto)
    except json.JSONDecodeError:
        return {"redactado": texto}
    return resultado if isinstance(resultado, dict) else {"redactado": resultado}


def registrar(evento: str, **datos) -> None:
    """Escribe una línea JSON en logs/audit.jsonl con los datos redactados."""
    restantes = dict(datos)
    propios = {campo: restantes.pop(campo, None) for campo in _CAMPOS_PROPIOS}
    payload = {
        "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
        "evento": evento,
        **propios,
        "datos": _redactar_datos(restantes),
    }

    ruta = _ruta_auditoria()
    with _LOCK:
        _asegurar_handler(ruta)
        _LOG.info(evento, extra={"audit_payload": payload})


def leer(evento: str | None = None, limite: int = 200) -> list[dict]:
    """Lee las últimas entradas de logs/audit.jsonl, filtrando opcionalmente por evento."""
    if limite <= 0:
        return []
    ruta = _ruta_auditoria()
    if not ruta.is_file():
        return []

    entradas: list[dict] = []
    with _LOCK:
        lineas = ruta.read_text(encoding="utf-8").splitlines()

    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue
        try:
            item = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict):
            continue
        if evento is not None and item.get("evento") != evento:
            continue
        entradas.append(item)

    return entradas[-limite:]
