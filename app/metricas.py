"""Métricas de sistema, contenedor OVMS y latencias de inferencia."""

import json
import re
import subprocess
import threading
from pathlib import Path

import psutil

from app.config import cargar_config

_RE_TAMANO = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]+)\s*$")
_FACTORES_MB = {
    "B": 1.0 / (1024.0 * 1024.0),
    "KB": 1.0 / 1000.0,
    "KIB": 1.0 / 1024.0,
    "MB": 1.0,
    "MIB": 1.0,
    "GB": 1000.0,
    "GIB": 1024.0,
    "TB": 1000.0 * 1000.0,
    "TIB": 1024.0 * 1024.0,
}


def _a_mb(texto: str) -> float | None:
    """Convierte cadenas como '2.85GiB' o '512MB' a megabytes."""
    coincidencia = _RE_TAMANO.match(texto)
    if not coincidencia:
        return None
    valor = float(coincidencia.group(1))
    unidad = coincidencia.group(2).upper()
    factor = _FACTORES_MB.get(unidad)
    if factor is None:
        return None
    return round(valor * factor, 1)


def _a_pct(texto: str) -> float | None:
    """Convierte cadenas como '12.34%' a float."""
    limpio = texto.strip().rstrip("%").strip()
    if not limpio:
        return None
    try:
        return round(float(limpio), 2)
    except ValueError:
        return None


# `docker stats --no-stream` tarda ~2 s en esta Mac (espera dos muestras). Se consulta en un
# hilo con más margen y `instantanea` espera poco: si no llega, usa la última lectura (G-B).
_DOCKER_TIMEOUT_S = 5.0
_ESPERA_S = 1.0
_ovms_ultima: dict[str, float] | None = None
_ovms_hilo: threading.Thread | None = None
_ovms_lock = threading.Lock()


def _leer_ovms_docker() -> dict[str, float] | None:
    """Consulta `docker stats ovms` de forma tolerante si Docker no está disponible."""
    try:
        res = subprocess.run(
            ["docker", "stats", "ovms", "--no-stream", "--format", "json"],
            capture_output=True,
            text=True,
            timeout=_DOCKER_TIMEOUT_S,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None

    if res.returncode != 0 or not res.stdout.strip():
        return None

    primera_linea = res.stdout.strip().splitlines()[0]
    try:
        datos = json.loads(primera_linea)
    except json.JSONDecodeError:
        return None
    if not isinstance(datos, dict):
        return None

    cpu_pct = _a_pct(str(datos.get("CPUPerc", "")))
    mem_uso = str(datos.get("MemUsage", "")).split("/", 1)[0]
    ram_mb = _a_mb(mem_uso)
    if cpu_pct is None or ram_mb is None:
        return None
    return {"cpu_pct": cpu_pct, "ram_mb": ram_mb}


def _refrescar_ovms() -> None:
    global _ovms_ultima
    valor = _leer_ovms_docker()
    with _ovms_lock:
        _ovms_ultima = valor


def _ovms() -> dict[str, float] | None:
    """Lanza una lectura si no hay otra en curso y espera hasta `_ESPERA_S` por ella."""
    global _ovms_hilo
    with _ovms_lock:
        if _ovms_hilo is None or not _ovms_hilo.is_alive():
            _ovms_hilo = threading.Thread(target=_refrescar_ovms, daemon=True)
            _ovms_hilo.start()
        hilo = _ovms_hilo
    hilo.join(timeout=_ESPERA_S)
    with _ovms_lock:
        return _ovms_ultima


def instantanea() -> dict:
    """Devuelve una fotografía rápida del uso de máquina, OVMS y configuración activa."""
    mem = psutil.virtual_memory()
    cfg = cargar_config()
    return {
        "cpu_pct": round(float(psutil.cpu_percent(interval=None)), 1),
        "ram_usada_gb": round(mem.used / (1024**3), 2),
        "ram_total_gb": round(mem.total / (1024**3), 2),
        "ovms": _ovms(),
        "gpu": "no usada",
        "npu": "no disponible",
        "modelo": cfg["MODELO"],
        "precision": "INT4",
        "dispositivo": "CPU",
    }


def _percentil(ordenados: list[float], p: float) -> float | None:
    """Calcula un percentil con interpolación lineal sobre una lista ya ordenada."""
    if not ordenados:
        return None
    if len(ordenados) == 1:
        return round(ordenados[0], 1)
    indice = (len(ordenados) - 1) * (p / 100.0)
    bajo = int(indice)
    alto = min(bajo + 1, len(ordenados) - 1)
    fraccion = indice - bajo
    valor = ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * fraccion
    return round(valor, 1)


def resumen_latencias(con, ultimos: int = 50) -> dict:
    """Resume p50, p95, ttft_p50 y promedio de tokens_por_s de las últimas ejecuciones."""
    if ultimos <= 0:
        return {"p50": None, "p95": None, "ttft_p50": None, "tokens_por_s": None}

    filas = con.execute(
        """
        SELECT latencia_ms, ttft_ms, tokens_por_s
        FROM ejecuciones
        WHERE latencia_ms IS NOT NULL
           OR ttft_ms IS NOT NULL
           OR tokens_por_s IS NOT NULL
        ORDER BY id DESC
        LIMIT ?
        """,
        (ultimos,),
    ).fetchall()

    latencias = sorted(float(f[0]) for f in filas if f[0] is not None)
    ttfts = sorted(float(f[1]) for f in filas if f[1] is not None)
    tasas = [float(f[2]) for f in filas if f[2] is not None]

    return {
        "p50": _percentil(latencias, 50),
        "p95": _percentil(latencias, 95),
        "ttft_p50": _percentil(ttfts, 50),
        "tokens_por_s": round(sum(tasas) / len(tasas), 1) if tasas else None,
    }


def perfil_maquina() -> dict:
    """Lee el perfil de hardware generado por scripts/perfil_maquina.sh."""
    ruta = Path("salidas/perfil_maquina.json")
    if not ruta.is_file():
        return {}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return datos if isinstance(datos, dict) else {}
