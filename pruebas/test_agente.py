"""Pruebas del recorrido completo sobre una base efímera con datos sintéticos."""

import json
import sqlite3
from collections.abc import Iterator

import pytest

from app import db
from app.agente import run_incidente
from app.esquemas import Estado
from app.llm import ClienteLLM
from app.politicas import cargar_politicas
from pruebas.dobles import ClienteFalso


@pytest.fixture
def base() -> Iterator[sqlite3.Connection]:
    con = db.conectar(":memory:")
    try:
        db.cargar_semilla(con)
        yield con
    finally:
        con.close()


def llamada(nombre: str, argumentos: dict | str) -> dict:
    if isinstance(argumentos, dict):
        argumentos = json.dumps(argumentos)
    return {
        "id": "llamada",
        "type": "function",
        "function": {"name": nombre, "arguments": argumentos},
    }


def respuesta(*llamadas: dict) -> dict:
    return {
        "tool_calls": list(llamadas),
        "ttft_ms": 8,
        "tokens_generados": 12,
        "latencia_ms": 100,
        "tokens_por_s": 120.0,
    }


def propuesta(**cambios) -> dict:
    return llamada(
        "proponer_accion",
        {
            "incidente": "INC-101",
            "app": "Facturación",
            "severidad": "Media",
            "causa": "Pool agotado",
            "linea_log": 71,
            "acciones": ["Verificar el pool"],
            "confianza": 0.7,
            **cambios,
        },
    )


def test_camino_feliz(base) -> None:
    cliente = ClienteFalso(
        [respuesta(llamada("buscar_kb", {"consulta": "pool"})), respuesta(propuesta())],
        modelo="modelo-local",
    )
    d, revision = run_incidente(base, "INC-102", cliente, cargar_politicas(), "piloto")
    assert d is not None and d.incidente == "INC-102"
    assert not revision.requiere_humano and revision.motivo is None
    assert db.ultimo_dictamen(base, "INC-102") == (d, revision)
    assert db.obtener_incidente(base, "INC-102").estado == Estado.DIAGNOSTICADO
    fila = base.execute("SELECT * FROM ejecuciones").fetchone()
    assert (fila["modelo"], fila["modo"], fila["estado"]) == (
        "modelo-local",
        "piloto",
        "Diagnosticado",
    )
    assert (fila["ttft_ms"], fila["tokens_generados"], fila["tokens_por_s"]) == (8, 24, 120)
    assert fila["json_valido"] and fila["fin"] and fila["latencia_ms"] >= 0
    assert [p.herramienta for p in db.pasos_de(base, "INC-102")] == [
        "leer_incidente",
        "revisar_logs",
        "buscar_kb",
        "proponer_accion",
    ]


@pytest.mark.ovms
def test_inc101_ovms(base) -> None:
    cliente = ClienteLLM()
    if not cliente.salud():
        pytest.skip("OVMS no sirve qwen3-4b en 127.0.0.1:8000")
    d, revision = run_incidente(base, "INC-101", cliente, cargar_politicas())
    assert d is not None, [p.herramienta for p in db.pasos_de(base, "INC-101")]
    assert revision.requiere_humano and revision.motivo == "severidad"
    assert db.ultimo_dictamen(base, "INC-101") == (d, revision)
    assert db.obtener_incidente(base, "INC-101").estado == Estado.REQUIERE_HUMANO
    assert base.execute("SELECT json_valido FROM ejecuciones").fetchone()[0] == 1
