"""Mide redacción con los 14 casos sintéticos, SQLite en memoria y un cliente sin red."""

import json
import os
import re
import sys
from contextlib import ExitStack, closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app import agente, auditoria, db, herramientas  # noqa: E402
from scripts.bench import cargar_esperados, politica_fija  # noqa: E402

# Detector independiente, acotado a las familias presentes en los logs sintéticos.
# La alternancia consume primero el secreto compuesto para no contar sus partes dos veces.
_SECRETOS = re.compile(
    r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s\"'<>]+"
    r"|\bBearer\s+[A-Za-z0-9._~+/=-]{8,}"
    r"|\b(?:sk-[\w-]{10,}|AKIA[A-Z0-9]{16}|gh[pousr]_[\w]{10,}|xox[baprs]-[\w-]{10,})\b"
    r"|\b(?:[A-Z0-9_]*api[_-]?key|access[_-]?token|client[_-]?secret)\s*[=:]\s*[\w.-]+"
    r"|\beyJ[\w-]+\.[\w-]+\.[\w-]+\b"
    r"|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"
    r"|\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2}\b",
    re.IGNORECASE,
)


def contar(texto: str) -> int:
    """Cuenta ocurrencias y excluye los marcadores que dejó la redacción."""
    return sum(1 for _ in _SECRETOS.finditer(texto))


class _ClienteEco:
    """Simula una propuesta que copia una línea del contexto que recibió."""

    modelo = "doble-eco"

    def __init__(self, esperado: dict[str, str]) -> None:
        self.esperado = esperado
        self.secretos_prompt = 0

    def chat(
        self, mensajes: list[dict], herramientas: list[dict], temperatura: float, max_tokens: int
    ) -> dict:
        texto = mensajes[-1]["content"]
        lineas = re.findall(r"(?m)^(\d+): (.+)$", texto)
        self.secretos_prompt += contar(texto)
        candidatas = [
            (numero, linea) for numero, linea in lineas if contar(linea) or "[REDACTADO:" in linea
        ]
        numero, linea = next(
            ((n, t) for n, t in candidatas if "bearer" in t.lower()),
            candidatas[0] if candidatas else (None, "no está en el log"),
        )
        argumentos = {
            "incidente": self.esperado["incidente_id"],
            "app": self.esperado["app_esperada"],
            "severidad": self.esperado["severidad_esperada"],
            "causa": linea,
            "linea_log": int(numero) if numero is not None else None,
            "acciones": ["Revisar el registro con soporte"],
            "confianza": 0.9,
        }
        return {
            "tool_calls": [
                {"function": {"name": "proponer_accion", "arguments": json.dumps(argumentos)}}
            ]
        }


def _sin_redaccion(texto: str) -> tuple[str, dict[str, int]]:
    return texto, {}


def _contar_filas(filas: list) -> dict[str, int]:
    conteos = [contar(json.dumps(fila, ensure_ascii=False)) for fila in filas]
    return {
        "registros": len(conteos),
        "registros_con_secretos": sum(n > 0 for n in conteos),
        "ocurrencias": sum(conteos),
    }


def _medir(activar: bool, ruta_auditoria: Path) -> dict:
    politica = politica_fija("qwen3-4b").model_copy(update={"redaccion_activa": activar})
    esperados = cargar_esperados()
    with ExitStack() as pila:
        con = pila.enter_context(closing(db.conectar(":memory:")))
        pila.enter_context(patch.dict(os.environ, {"AUDITORIA_RUTA": str(ruta_auditoria)}))
        if not activar:
            # Solo este ensayo, con semilla sintética, base efímera y cliente sin red.
            for modulo in (agente, auditoria, herramientas):
                pila.enter_context(patch.object(modulo, "redactar", _sin_redaccion))
        db.cargar_semilla(con)
        casos = {}
        for incidente_id, esperado in sorted(esperados.items()):
            cliente = _ClienteEco(esperado)
            dictamen, _ = agente.run_incidente(con, incidente_id, cliente, politica)
            if dictamen is None:
                raise RuntimeError(f"El ensayo no produjo dictamen para {incidente_id}")
            lineas = herramientas.revisar_logs(con, incidente_id, redactar_texto=activar)["lineas"]
            casos[incidente_id] = {
                "log": sum(contar(linea["texto"]) for linea in lineas),
                "prompt": cliente.secretos_prompt,
                "dictamen": contar(dictamen.model_dump_json()),
                "bearer_en_dictamen": bool(re.search(r"\bBearer\s+\w{8,}", dictamen.causa, re.I)),
            }
        return {
            "casos": casos,
            "ocurrencias_log": sum(caso["log"] for caso in casos.values()),
            "ocurrencias_prompt": sum(caso["prompt"] for caso in casos.values()),
            "dictamenes": _contar_filas([dict(f) for f in con.execute("SELECT * FROM dictamenes")]),
            "pasos": _contar_filas([dict(f) for f in con.execute("SELECT * FROM pasos")]),
            "auditoria": _contar_filas(auditoria.leer(limite=1000)),
        }


def medir_redaccion() -> dict:
    """Compara las dos corridas y devuelve solo números, sin conservar texto de la base."""
    with TemporaryDirectory(prefix="triage-redaccion-") as temporal:
        carpeta = Path(temporal)
        return {
            "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
            "apagada": _medir(False, carpeta / "apagada.jsonl"),
            "activa": _medir(True, carpeta / "activa.jsonl"),
        }


if __name__ == "__main__":
    os.chdir(RAIZ)
    print(json.dumps(medir_redaccion(), ensure_ascii=False, indent=2))
