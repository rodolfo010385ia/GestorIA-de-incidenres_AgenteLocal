"""Pruebas de la cola y de los tres modos sin OVMS."""

import json
import sqlite3
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import db, modos
from app.esquemas import Ejecucion, Estado
from app.politicas import cargar_politicas
from pruebas.dobles import ClienteFalso


@pytest.fixture
def base() -> Iterator[sqlite3.Connection]:
    with closing(db.conectar(":memory:")) as con:
        db.cargar_semilla(con)
        yield con


def _respuesta() -> dict:
    propuesta = {
        "incidente": "INC-101",
        "app": "Portal RH",
        "severidad": "Media",
        "causa": "no está en el log",
        "acciones": ["Revisar la configuración"],
        "confianza": 0.9,
    }
    return {
        "tool_calls": [
            {
                "id": "propuesta",
                "type": "function",
                "function": {"name": "proponer_accion", "arguments": json.dumps(propuesta)},
            }
        ],
        "ttft_ms": 8,
        "tokens_generados": 12,
        "latencia_ms": 100,
    }


def _filas_ejecuciones(con: sqlite3.Connection) -> list[tuple]:
    return [
        tuple(fila)
        for fila in con.execute(
            "SELECT incidente_id, modo, estado, fin FROM ejecuciones ORDER BY id"
        )
    ]


@pytest.mark.parametrize(
    ("ejecutar", "extras", "esperado"),
    [
        (modos.un_paso, (), None),
        (modos.un_intervalo, (), []),
        (modos.piloto, (threading.Event(),), []),
    ],
)
def test_cola_vacia(ejecutar, extras, esperado) -> None:
    with closing(db.conectar(":memory:")) as con:
        db.crear_esquema(con)
        cliente = ClienteFalso([])
        assert ejecutar(con, cliente, cargar_politicas(), *extras) == esperado
        assert not cliente.llamadas
        assert _filas_ejecuciones(con) == []


def test_un_paso_procesa_un_incidente(base) -> None:
    cliente = ClienteFalso([_respuesta()])
    assert modos.un_paso(base, cliente, cargar_politicas()) == "INC-101"
    [(incidente, modo, estado, fin)] = _filas_ejecuciones(base)
    assert (incidente, modo, estado) == ("INC-101", "pasos", Estado.REQUIERE_HUMANO)
    assert fin
    assert db.siguiente_nuevo(base).id == "INC-102"


def test_un_intervalo_limita_el_lote(base) -> None:
    politicas = cargar_politicas()
    politicas.lote = 3
    cliente = ClienteFalso([_respuesta() for _ in range(14)])
    assert modos.un_intervalo(base, cliente, politicas) == ["INC-101", "INC-102", "INC-103"]
    assert db.siguiente_nuevo(base).id == "INC-104"

    lotes = [modos.un_intervalo(base, cliente, politicas) for _ in range(4)]
    assert [len(lote) for lote in lotes] == [3, 3, 3, 2]
    assert len(cliente.llamadas) == 14
    assert all(modo == "intervalos" and fin for _, modo, _, fin in _filas_ejecuciones(base))
    assert db.siguiente_nuevo(base) is None


def test_piloto_vacia_la_cola(base) -> None:
    esperados = [inc.id for inc in db.listar_incidentes(base, Estado.NUEVO)]
    cliente = ClienteFalso([_respuesta() for _ in esperados])
    assert modos.piloto(base, cliente, cargar_politicas(), threading.Event()) == esperados
    assert all(modo == "piloto" and fin for _, modo, _, fin in _filas_ejecuciones(base))
    assert db.siguiente_nuevo(base) is None
    assert db.listar_incidentes(base, Estado.EN_ANALISIS) == []


def test_pausar_piloto_termina_el_incidente_en_curso(base, monkeypatch) -> None:
    detener = threading.Event()
    cliente = ClienteFalso([_respuesta()])
    responder = cliente.chat

    def chat(*args, **kwargs) -> dict:
        assert db.obtener_incidente(base, "INC-101").estado == Estado.EN_ANALISIS
        detener.set()
        return responder(*args, **kwargs)

    monkeypatch.setattr(cliente, "chat", chat)
    politicas = cargar_politicas()
    assert modos.piloto(base, cliente, politicas, detener) == ["INC-101"]
    assert modos.piloto(base, cliente, politicas, detener) == []
    [(incidente, modo, estado, fin)] = _filas_ejecuciones(base)
    assert (incidente, modo, estado) == ("INC-101", "piloto", Estado.REQUIERE_HUMANO)
    assert fin
    assert db.listar_incidentes(base, Estado.EN_ANALISIS) == []
    assert db.siguiente_nuevo(base).id == "INC-102"


@pytest.mark.parametrize(
    ("ejecutar", "extras", "esperado"),
    [
        (modos.un_paso, (), "INC-101"),
        (modos.un_intervalo, (), ["INC-101"]),
        (modos.piloto, (threading.Event(),), [f"INC-{n}" for n in range(101, 115)]),
    ],
)
def test_recupera_una_vez_al_iniciar(base, monkeypatch, ejecutar, extras, esperado) -> None:
    db.cambiar_estado(base, "INC-101", Estado.EN_ANALISIS, "agente")
    db.abrir_ejecucion(
        base,
        Ejecucion(incidente_id="INC-101", modo="pasos", modelo="falso", inicio=datetime.now(UTC)),
    )
    recuperar = db.recuperar_en_analisis
    recuperados = []

    def recuperar_y_contar(con: sqlite3.Connection) -> int:
        cantidad = recuperar(con)
        recuperados.append(cantidad)
        return cantidad

    monkeypatch.setattr(db, "recuperar_en_analisis", recuperar_y_contar)
    politicas = cargar_politicas()
    politicas.lote = 1
    cliente = ClienteFalso([_respuesta() for _ in range(14)])
    assert ejecutar(base, cliente, politicas, *extras) == esperado
    assert recuperados == [1]
    anterior, nueva, *_ = _filas_ejecuciones(base)
    assert (anterior[0], anterior[2]) == ("INC-101", Estado.ERROR) and anterior[3]
    assert (nueva[0], nueva[2]) == ("INC-101", Estado.REQUIERE_HUMANO) and nueva[3]
    assert db.listar_incidentes(base, Estado.EN_ANALISIS) == []


def test_otro_modo_espera_sin_recuperar_el_incidente_activo(tmp_path: Path, monkeypatch) -> None:
    ruta = str(tmp_path / "estado.db")
    with closing(db.conectar(ruta)) as con:
        db.cargar_semilla(con)
    en_curso = threading.Event()
    continuar = threading.Event()
    recuperar = db.recuperar_en_analisis
    segundo_recupera = threading.Event()
    politicas = cargar_politicas()
    politicas.lote = 1

    def recuperar_y_observar(con: sqlite3.Connection) -> int:
        if en_curso.is_set():
            segundo_recupera.set()
        return recuperar(con)

    def paso() -> str | None:
        cliente = ClienteFalso([_respuesta()])
        responder = cliente.chat

        def chat(*args, **kwargs) -> dict:
            en_curso.set()
            assert continuar.wait(10)
            return responder(*args, **kwargs)

        monkeypatch.setattr(cliente, "chat", chat)
        with closing(db.conectar(ruta)) as con:
            return modos.un_paso(con, cliente, politicas)

    def intervalo() -> list[str]:
        with closing(db.conectar(ruta)) as con:
            return modos.un_intervalo(con, ClienteFalso([_respuesta()]), politicas)

    monkeypatch.setattr(db, "recuperar_en_analisis", recuperar_y_observar)
    with ThreadPoolExecutor(max_workers=2) as hilos:
        primero = hilos.submit(paso)
        try:
            assert en_curso.wait(5)
            segundo = hilos.submit(intervalo)
            with pytest.raises(TimeoutError):
                segundo.result(timeout=0.2)
            assert not segundo_recupera.is_set()
            with closing(db.conectar(ruta)) as con:
                assert db.obtener_incidente(con, "INC-101").estado == Estado.EN_ANALISIS
        finally:
            continuar.set()
        assert primero.result(timeout=5) == "INC-101"
        assert segundo.result(timeout=5) == ["INC-102"]

    with closing(db.conectar(ruta)) as con:
        filas = _filas_ejecuciones(con)
        assert [(incidente, modo) for incidente, modo, _, _ in filas] == [
            ("INC-101", "pasos"),
            ("INC-102", "intervalos"),
        ]
        assert all(estado != Estado.ERROR and fin for _, _, estado, fin in filas)
        assert db.listar_incidentes(con, Estado.EN_ANALISIS) == []
