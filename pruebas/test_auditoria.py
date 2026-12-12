"""Pruebas unitarias y de integración para app/auditoria.py."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from app import auditoria, db
from app.agente import run_incidente
from app.esquemas import Estado, Incidente
from app.politicas import Politicas
from app.redaccion import redactar
from pruebas.dobles import ClienteFalso


def _politicas_prueba() -> Politicas:
    return Politicas(
        host="127.0.0.1",
        guardia_activa=True,
        redaccion_activa=True,
        herramientas=[
            "leer_incidente",
            "revisar_logs",
            "buscar_kb",
            "consultar_historial",
            "proponer_accion",
        ],
        rutas_lectura=["datos/"],
        rutas_escritura=["salidas/"],
        acciones_bloqueadas=["reiniciar produccion"],
        severidades_a_humano=["Alta"],
        umbral_confianza=0.70,
        modo="pasos",
        intervalo_s=5,
        lote=5,
        max_pasos=6,
        modelo_activo="qwen3-4b",
    )


def test_registrar_crea_directorio_y_escribe_jsonl(tmp_repo: Path) -> None:
    auditoria.registrar(
        "transicion",
        incidente_id="INC-101",
        desde="Nuevo",
        hacia="En análisis",
        actor="agente",
        nota="json_invalido",
    )

    archivo = tmp_repo / "logs" / "audit.jsonl"
    assert archivo.is_file()
    lineas = archivo.read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 1

    registro = json.loads(lineas[0])
    assert registro["evento"] == "transicion"
    assert registro["incidente_id"] == "INC-101"
    assert registro["ejecucion_id"] is None
    assert registro["modelo"] is None
    assert "ts" in registro
    assert registro["datos"] == {
        "desde": "Nuevo",
        "hacia": "En análisis",
        "actor": "agente",
        "nota": "json_invalido",
    }


def test_registrar_redacta_secretos_en_datos(tmp_repo: Path) -> None:
    auditoria.registrar(
        "herramienta",
        incidente_id="INC-111",
        ejecucion_id=3,
        modelo="qwen3-4b",
        nota="Bearer tok_super_secreto_12345 usuario@empresa-demo.mx 10.0.1.45",
        api_key="sk_test_secreta_999",
    )

    entradas = auditoria.leer()
    assert len(entradas) == 1
    crudo = json.dumps(entradas[0], ensure_ascii=False)
    assert "tok_super_secreto_12345" not in crudo
    assert "usuario@empresa-demo.mx" not in crudo
    assert "10.0.1.45" not in crudo
    assert "sk_test_secreta_999" not in crudo
    assert "[REDACTADO:bearer]" in crudo
    assert "[REDACTADO:correo]" in crudo
    assert "[REDACTADO:ipv4]" in crudo


def test_leer_filtra_por_evento_y_respeta_limite(tmp_repo: Path) -> None:
    assert auditoria.leer() == []

    auditoria.registrar("transicion", incidente_id="INC-101", nota="n1")
    auditoria.registrar("herramienta", incidente_id="INC-101", ejecucion_id=1, n=1)
    auditoria.registrar("transicion", incidente_id="INC-102", nota="n2")
    auditoria.registrar("dictamen", incidente_id="INC-101", ejecucion_id=1, modelo="qwen3-4b")

    transiciones = auditoria.leer(evento="transicion")
    assert len(transiciones) == 2
    assert [t["incidente_id"] for t in transiciones] == ["INC-101", "INC-102"]
    assert transiciones[1]["datos"]["nota"] == "n2"

    ultimas = auditoria.leer(limite=2)
    assert len(ultimas) == 2
    assert [e["evento"] for e in ultimas] == ["transicion", "dictamen"]
    assert auditoria.leer(limite=0) == []


def test_leer_ignora_lineas_corruptas(tmp_repo: Path) -> None:
    ruta = tmp_repo / "logs" / "audit.jsonl"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        "\n{no es json\n"
        + json.dumps({"evento": "salida_bloqueada", "datos": {"host": "example.com"}})
        + "\n",
        encoding="utf-8",
    )

    entradas = auditoria.leer(evento="salida_bloqueada")
    assert len(entradas) == 1
    assert entradas[0]["datos"]["host"] == "example.com"


def test_corrida_inc_101_deja_transicion_herramienta_y_dictamen_sin_secretos(
    tmp_repo: Path, con: sqlite3.Connection
) -> None:
    con.row_factory = sqlite3.Row
    db.crear_esquema(con)
    logs_dir = tmp_repo / "datos" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "INC-101.log").write_text(
        "2026-12-11T10:00:00Z INFO inicio usuario@empresa-demo.mx desde 10.0.0.5\n"
        "2026-12-11T10:00:01Z ERROR pool de conexiones agotado Bearer secreto_demo_abc\n",
        encoding="utf-8",
    )

    ahora = datetime.now(UTC)
    con.execute(
        "INSERT INTO apps (id, nombre, dueno, stack, criticidad, runbook) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ("APP-07", "Portal RH", "Equipo RH", "Python/FastAPI", "Alta", "RB-PRH-03"),
    )
    inc = Incidente(
        id="INC-101",
        app_reportada="Portal RH",
        titulo="Error 502 al iniciar sesión",
        descripcion="Falla de autenticación",
        ruta_log="INC-101.log",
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

    argumentos_dictamen = {
        "incidente": "INC-101",
        "app": "Portal RH",
        "severidad": "Alta",
        "causa": "Pool de conexiones agotado en línea 2",
        "linea_log": 2,
        "acciones": ["Verificar conexiones activas en PostgreSQL"],
        "confianza": 0.91,
    }
    cliente = ClienteFalso(
        [
            {
                "mensaje": {"role": "assistant", "content": ""},
                "tool_calls": [
                    {
                        "id": "call_1",
                        "function": {
                            "name": "proponer_accion",
                            "arguments": json.dumps(argumentos_dictamen),
                        },
                    }
                ],
                "ttft_ms": 120,
                "tokens_generados": 45,
                "tokens_por_s": 18.5,
                "latencia_ms": 400,
            }
        ]
    )

    dictamen, revision = run_incidente(con, "INC-101", cliente, _politicas_prueba())
    assert dictamen is not None
    assert revision.requiere_humano is True

    eventos = {e["evento"] for e in auditoria.leer()}
    assert {"transicion", "herramienta", "dictamen"}.issubset(eventos)

    contenido = (tmp_repo / "logs" / "audit.jsonl").read_text(encoding="utf-8")
    _, conteo_secretos = redactar(contenido)
    assert sum(conteo_secretos.values()) == 0
