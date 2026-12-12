"""Configuración local con valores predeterminados."""

import os
from pathlib import Path

DEFAULTS = {
    "OVMS_URL": "http://127.0.0.1:8000/v3",
    "MODELO": "qwen3-4b",
    "MODELO_COMPARACION": "qwen3-1.7b",
    "DB_RUTA": "estado.db",
    "AUDITORIA_RUTA": "logs/audit.jsonl",
    "TABLERO_PUERTO": "8501",
    "REVISOR": "operador",
}


def cargar_config(ruta: str = ".env") -> dict[str, str]:
    """Lee configuración local; el entorno tiene prioridad sobre el archivo."""
    valores = DEFAULTS.copy()
    archivo = Path(ruta)
    if archivo.is_file():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                if clave.strip() in valores:
                    valores[clave.strip()] = valor.strip().strip("\"'")
    return {clave: os.environ.get(clave, valor) for clave, valor in valores.items()}
