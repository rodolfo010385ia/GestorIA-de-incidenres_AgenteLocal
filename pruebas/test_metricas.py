"""Pruebas unitarias para app/metricas.py sin requerir Docker."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import db, metricas
from app.esquemas import Ejecucion, Estado, Incidente


def _insertar_incidente(con: sqlite3.Connection, inc_id: str = "INC-101") -> None:
    ahora = datetime.now(UTC)
    inc = Incidente(
        id=inc_id,
        app_reportada="Portal RH",
        titulo="Error 502",
        descripcion="Falla",
        ruta_log=f"{inc_id}.log",
        severidad_reportada="Alta",
        estado=Estado.NUEVO,
        creado_en=ahora,
        actualizado_en=ahora,
    )
    con.execute(
        """
        INSERT INTO incidentes (
            id, app_reportada, titulo, descripcion, ruta_log,
            severidad_reportada, estado, creado_en, actualizado_en
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            inc.id,
            inc.app_reportada,
            inc.titulo,
            inc.descripcion,
            inc.ruta_log,
            inc.severidad_reportada,
            inc.estado.value,
            inc.creado_en.isoformat(),
            inc.actualizado_en.isoformat(),
        ),
    )
    con.commit()


def test_instantanea_con_doble_docker_y_rapida(monkeypatch: pytest.MonkeyPatch) -> None:
    salida_docker = json.dumps(
        {
            "CPUPerc": "24.50%",
            "MemUsage": "2.5GiB / 8GiB",
            "Name": "ovms",
        }
    )

    def _falso_run(*args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=salida_docker + "\n", stderr="")

    monkeypatch.setattr(metricas.subprocess, "run", _falso_run)

    inicio = time.perf_counter()
    snap = metricas.instantanea()
    duracion = time.perf_counter() - inicio

    assert duracion < 1.5
    assert isinstance(snap["cpu_pct"], float)
    assert snap["ram_total_gb"] > 0
    assert snap["ram_usada_gb"] >= 0
    assert snap["ovms"] == {"cpu_pct": 24.5, "ram_mb": 2560.0}
    assert snap["gpu"] == "no usada"
    assert snap["npu"] == "no disponible"
    assert snap["modelo"] == "qwen3-4b"
    assert snap["precision"] == "INT4"
    assert snap["dispositivo"] == "CPU"


@pytest.mark.parametrize(
    "efecto",
    [
        FileNotFoundError("docker no instalado"),
        subprocess.TimeoutExpired(cmd="docker", timeout=1.0),
        SimpleNamespace(returncode=1, stdout="", stderr="Cannot connect to Docker"),
        SimpleNamespace(returncode=0, stdout="no-json\n", stderr=""),
    ],
)
def test_instantanea_tolerante_sin_docker(monkeypatch: pytest.MonkeyPatch, efecto: object) -> None:
    def _falso_run(*args, **kwargs):
        if isinstance(efecto, Exception):
            raise efecto
        return efecto

    monkeypatch.setattr(metricas.subprocess, "run", _falso_run)

    snap = metricas.instantanea()
    assert snap["ovms"] is None
    assert snap["gpu"] == "no usada"
    assert snap["npu"] == "no disponible"


def test_resumen_latencias_vacio_y_con_datos(con: sqlite3.Connection) -> None:
    db.crear_esquema(con)
    assert metricas.resumen_latencias(con) == {
        "p50": None,
        "p95": None,
        "ttft_p50": None,
        "tokens_por_s": None,
    }

    _insertar_incidente(con, "INC-101")
    base = datetime.now(UTC)
    latencias = [1000, 2000, 3000, 4000, 5000]
    ttfts = [100, 200, 300, 400, 500]
    tasas = [10.0, 20.0, 30.0, 40.0, 50.0]

    for idx, (lat, ttft, tasa) in enumerate(zip(latencias, ttfts, tasas, strict=True)):
        ej_id = db.abrir_ejecucion(
            con,
            Ejecucion(
                incidente_id="INC-101",
                modo="pasos",
                modelo="qwen3-4b",
                inicio=base + timedelta(seconds=idx),
            ),
        )
        db.cerrar_ejecucion(
            con,
            ej_id,
            estado=Estado.DIAGNOSTICADO,
            latencia_ms=lat,
            ttft_ms=ttft,
            tokens_por_s=tasa,
        )

    resumen = metricas.resumen_latencias(con, ultimos=50)
    assert resumen["p50"] == 3000.0
    assert resumen["p95"] == 4800.0
    assert resumen["ttft_p50"] == 300.0
    assert resumen["tokens_por_s"] == 30.0

    # Respeta el límite de últimos registros (los 2 más recientes: 4000 y 5000)
    recientes = metricas.resumen_latencias(con, ultimos=2)
    assert recientes["p50"] == 4500.0
    assert recientes["tokens_por_s"] == 45.0


def test_perfil_maquina_lee_json_y_es_tolerante(tmp_repo: Path) -> None:
    assert metricas.perfil_maquina() == {}

    salidas = tmp_repo / "salidas"
    salidas.mkdir()
    (salidas / "perfil_maquina.json").write_text("{corrupto", encoding="utf-8")
    assert metricas.perfil_maquina() == {}

    perfil = {"maquina": "MacBookPro16,1", "cpu": "Intel Core i9-9880H", "npu": "ninguna"}
    (salidas / "perfil_maquina.json").write_text(json.dumps(perfil), encoding="utf-8")
    assert metricas.perfil_maquina() == perfil


def test_instantanea_con_docker_lento_usa_la_ultima_lectura(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`docker stats` tarda ~2 s en la Mac: la llamada no espera de más y la siguiente lo ve."""
    salida_docker = json.dumps({"CPUPerc": "50.00%", "MemUsage": "3.5GiB / 8GiB"})

    def _lento(*args, **kwargs):
        time.sleep(0.3)
        return SimpleNamespace(returncode=0, stdout=salida_docker + "\n", stderr="")

    monkeypatch.setattr(metricas, "_ESPERA_S", 0.05)
    monkeypatch.setattr(metricas, "_ovms_ultima", None)
    monkeypatch.setattr(metricas.subprocess, "run", _lento)

    inicio = time.perf_counter()
    assert metricas.instantanea()["ovms"] is None
    assert time.perf_counter() - inicio < 0.3
    time.sleep(0.4)
    assert metricas.instantanea()["ovms"] == {"cpu_pct": 50.0, "ram_mb": 3584.0}
