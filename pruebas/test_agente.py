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
    ej = base.execute("SELECT * FROM ejecuciones").fetchone()
    assert ej["json_valido"] and ej["tokens_generados"] > 0
    pasos = [p.herramienta for p in db.pasos_de(base, "INC-101")]
    print(
        f"INC-101 | {d.app} | línea {d.linea_log} | {ej['estado']} ({revision.motivo})"
        f" | {ej['latencia_ms']} ms | {', '.join(pasos)}"
    )


@pytest.mark.parametrize(
    ("incidente", "cambios", "motivo"),
    [
        ("INC-102", {"linea_log": 500}, "cita_invalida"),
        ("INC-102", {"linea_log": 1, "confianza": 0.5}, "cita_invalida"),
        ("INC-102", {"acciones": ["Borrar todos los datos"], "linea_log": 1}, "accion_bloqueada"),
        ("INC-102", {"severidad": "Alta", "acciones": ["Borrar datos"]}, "severidad"),
        ("INC-101", {"severidad": "Media", "acciones": ["Borrar datos"]}, "severidad"),
        ("INC-102", {"confianza": 0.69, "linea_log": None}, "confianza"),
        ("INC-102", {"causa": "no está en el log", "linea_log": None}, None),
    ],
)
def test_revision(base, incidente, cambios, motivo) -> None:
    cliente = ClienteFalso([respuesta(propuesta(**cambios))])
    d, r = run_incidente(base, incidente, cliente, cargar_politicas())
    assert d is not None
    assert r.motivo == motivo and r.requiere_humano == (motivo is not None)
    assert db.ultimo_dictamen(base, incidente) == (d, r)
    assert db.obtener_incidente(base, incidente).estado == (
        Estado.DIAGNOSTICADO if motivo is None else Estado.REQUIERE_HUMANO
    )


@pytest.mark.parametrize("corregido", [True, False])
def test_reintento_de_validacion(base, corregido) -> None:
    mala = llamada("proponer_accion", "{")
    cliente = ClienteFalso(
        [
            respuesta(mala, propuesta()),
            respuesta(propuesta() if corregido else propuesta(confianza=1.5)),
        ]
    )
    d, r = run_incidente(base, "INC-102", cliente, cargar_politicas())
    assert len(cliente.llamadas) == 2
    assert "objeto JSON" in cliente.llamadas[1]["mensajes"][-1]["content"]
    assert len(db.pasos_de(base, "INC-102")) == 4
    assert (d is not None) == corregido
    assert r.motivo == (None if corregido else "json_invalido")
    fila = base.execute("SELECT estado, json_valido, fin FROM ejecuciones").fetchone()
    assert fila["estado"] == ("Diagnosticado" if corregido else "Requiere humano")
    assert fila["json_valido"] == corregido and fila["fin"]


def test_respuesta_sin_propuesta_durante_correccion(base) -> None:
    cliente = ClienteFalso(
        [
            respuesta(propuesta(acciones=[])),
            respuesta(llamada("buscar_kb", {"consulta": "pool"})),
            respuesta(propuesta()),
        ]
    )
    d, r = run_incidente(base, "INC-102", cliente, cargar_politicas())
    assert d is None and r.motivo == "json_invalido" and len(cliente.llamadas) == 2
    assert db.obtener_incidente(base, "INC-102").estado == Estado.REQUIERE_HUMANO


@pytest.mark.parametrize("max_pasos", [1, 2, 6])
def test_agota_presupuesto_incluso_con_llamadas_en_paralelo(base, max_pasos) -> None:
    p = cargar_politicas().model_copy(update={"max_pasos": max_pasos})
    consulta = llamada("consultar_historial", {"app": "Facturación"})
    cliente = ClienteFalso([respuesta(*[consulta] * 6, propuesta())])
    d, r = run_incidente(base, "INC-102", cliente, p)
    assert d is None and r.motivo == "error"
    assert [paso.n for paso in db.pasos_de(base, "INC-102")] == list(range(1, max_pasos + 1))
    assert db.obtener_incidente(base, "INC-102").estado == Estado.ERROR
    assert len(cliente.llamadas) == 1


def test_solo_cita_lineas_enviadas_antes_de_la_propuesta(base) -> None:
    consulta = llamada("revisar_logs", {"incidente_id": "INC-101", "desde": 86})
    cliente = ClienteFalso([respuesta(consulta, propuesta(linea_log=87))])
    _, r = run_incidente(base, "INC-102", cliente, cargar_politicas())
    assert r.motivo == "cita_invalida"
    assert db.pasos_de(base, "INC-102")[2].argumentos["incidente_id"] == "INC-102"


def test_ovms_caido(base, monkeypatch) -> None:
    cliente = ClienteFalso([])

    def caido(*args, **kwargs):
        raise ConnectionError("OVMS fuera de servicio")

    monkeypatch.setattr(cliente, "chat", caido)
    d, r = run_incidente(base, "INC-101", cliente, cargar_politicas())
    assert d is None and r.requiere_humano and r.motivo == "error"
    assert db.obtener_incidente(base, "INC-101").estado == Estado.ERROR
    fila = base.execute("SELECT * FROM ejecuciones").fetchone()
    assert fila["estado"] == "Error" and fila["fin"] and not fila["json_valido"]
    assert fila["ttft_ms"] is None and fila["tokens_generados"] == 0


def test_segunda_toma_no_crea_otra_ejecucion(base) -> None:
    cliente = ClienteFalso([respuesta(propuesta())])
    run_incidente(base, "INC-102", cliente, cargar_politicas())
    with pytest.raises(db.TransicionInvalida):
        run_incidente(base, "INC-102", cliente, cargar_politicas())
    assert base.execute("SELECT COUNT(*) FROM ejecuciones").fetchone()[0] == 1


def test_mensajes_acotados_y_redactados(base, tmp_path, monkeypatch) -> None:
    from app import herramientas
    from app.redaccion import redactar

    monkeypatch.setattr(herramientas, "BASE_LOGS", tmp_path)
    secreto = "solo-para-prueba"
    texto = f"ERROR token=Bearer {secreto} password={secreto} ip=10.9.8.7"
    (tmp_path / "INC-111.log").write_text((texto + "\n") * 300)
    base.execute("UPDATE incidentes SET descripcion=? WHERE id='INC-111'", (texto,))
    p = cargar_politicas()
    p.herramientas.remove("consultar_historial")
    cliente = ClienteFalso(
        [
            respuesta(llamada("consultar_historial", {"app": "prueba"})),
            respuesta(llamada("revisar_logs", {"incidente_id": "INC-111", "desde": 240})),
            respuesta(llamada("proponer_accion", {"password": secreto})),
            respuesta(propuesta(linea_log=240)),
        ]
    )
    d, _ = run_incidente(base, "INC-111", cliente, p)
    assert d is not None and d.linea_log == 240
    assert len(cliente.llamadas) == 4
    assert not db.pasos_de(base, "INC-111")[2].permitido
    for envio in cliente.llamadas:
        assert {e["function"]["name"] for e in envio["herramientas"]} == set(p.herramientas)
        assert envio["max_tokens"] <= 512
        contexto = json.dumps([envio["herramientas"], envio["mensajes"]], ensure_ascii=False)
        assert len(contexto) <= 6000
        assert secreto not in contexto and "10.9.8.7" not in contexto
        assert not redactar(contexto)[1]
    assert "[REDACTADO:" in cliente.llamadas[0]["mensajes"][-1]["content"]


@pytest.mark.parametrize("operacion", ["guardar_dictamen", "cerrar_ejecucion", "cambiar_estado"])
def test_fallo_de_base_al_cerrar_revierte_el_dictamen(base, monkeypatch, operacion) -> None:
    original = getattr(db, operacion)
    fallo = False

    def fallar_una_vez(*args, **kwargs):
        nonlocal fallo
        if not fallo and (operacion != "cambiar_estado" or args[2] == Estado.DIAGNOSTICADO):
            fallo = True
            raise sqlite3.OperationalError("Fallo sintético de escritura")
        return original(*args, **kwargs)

    monkeypatch.setattr(db, operacion, fallar_una_vez)
    d, r = run_incidente(
        base, "INC-102", ClienteFalso([respuesta(propuesta())]), cargar_politicas()
    )
    assert fallo and d is None and r.motivo == "error"
    assert db.ultimo_dictamen(base, "INC-102") is None
    assert db.obtener_incidente(base, "INC-102").estado == Estado.ERROR
    fila = base.execute("SELECT estado, fin, json_valido FROM ejecuciones").fetchone()
    assert fila["estado"] == "Error" and fila["fin"] and not fila["json_valido"]


def test_fallo_de_lectura_en_herramienta(base, monkeypatch) -> None:
    def falla(*args, **kwargs):
        raise sqlite3.DatabaseError("Base ilegible")

    monkeypatch.setattr(db, "obtener_app", falla)
    cliente = ClienteFalso([respuesta(propuesta())])
    d, r = run_incidente(base, "INC-102", cliente, cargar_politicas())
    assert d is None and r.motivo == "error" and not cliente.llamadas
    assert db.obtener_incidente(base, "INC-102").estado == Estado.ERROR


def test_mensajes_de_los_14_casos_sin_secretos(base) -> None:
    from pruebas.test_redaccion import DETECTOR

    casos = db.listar_incidentes(base)
    assert len(casos) == 14
    for inc in casos:
        cliente = ClienteFalso(
            [
                respuesta(llamada("buscar_kb", {"consulta": inc.titulo})),
                respuesta(llamada("consultar_historial", {"app": inc.app_reportada})),
                respuesta(propuesta(linea_log=None)),
            ]
        )
        d, _ = run_incidente(base, inc.id, cliente, cargar_politicas())
        assert d is not None and len(cliente.llamadas) == 3
        for envio in cliente.llamadas:
            for mensaje in envio["mensajes"]:
                assert DETECTOR.search(mensaje["content"]) is None, inc.id


def test_audita_el_dictamen_sin_texto_libre(base, monkeypatch) -> None:
    eventos = []
    monkeypatch.setattr(
        "app.auditoria.registrar", lambda evento, **datos: eventos.append((evento, datos))
    )
    cliente = ClienteFalso([respuesta(propuesta())])
    run_incidente(base, "INC-102", cliente, cargar_politicas())
    [datos] = [datos for evento, datos in eventos if evento == "dictamen"]
    assert datos["incidente_id"] == "INC-102" and datos["ejecucion_id"]
    assert datos["requiere_humano"] is False
    assert "causa" not in datos and "acciones" not in datos
