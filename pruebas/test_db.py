"""Pruebas de app/db.py: esquema, carga, transiciones, consultas y WAL."""

import importlib.util
import itertools
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import auditoria, db
from app.esquemas import Dictamen, Ejecucion, Estado, Paso, ResultadoRevision

RAIZ = Path(__file__).resolve().parents[1]
DATOS = str(RAIZ / "datos")

# Tabla de transiciones de docs/ARCHITECTURE.md > Contratos, escrita aparte a propósito.
# En análisis -> Nuevo solo la hace recuperar_en_analisis, por eso no está aquí.
PERMITIDAS = {
    ("Nuevo", "En análisis"),
    ("En análisis", "Diagnosticado"),
    ("En análisis", "Requiere humano"),
    ("En análisis", "Error"),
    ("Diagnosticado", "Aprobado"),
    ("Diagnosticado", "Corregido"),
    ("Diagnosticado", "Rechazado"),
    ("Requiere humano", "Aprobado"),
    ("Requiere humano", "Corregido"),
    ("Requiere humano", "Rechazado"),
    ("Aprobado", "Atendido"),
    ("Corregido", "Atendido"),
    ("Error", "Nuevo"),
}


@pytest.fixture
def bd():
    """Base en memoria, con esquema y datos sintéticos."""
    con = db.conectar(":memory:")
    db.cargar_semilla(con, DATOS)
    yield con
    con.close()


@pytest.fixture
def eventos(monkeypatch):
    """Captura lo que se manda a la auditoría."""
    capturados: list[tuple[str, dict]] = []
    monkeypatch.setattr(auditoria, "registrar", lambda evento, **d: capturados.append((evento, d)))
    return capturados


def _fijar_estado(con, incidente_id: str, estado: str) -> None:
    """Prepara un caso de prueba saltándose las reglas (solo para pruebas)."""
    con.execute("UPDATE incidentes SET estado = ? WHERE id = ?", (estado, incidente_id))
    con.commit()


def _estado(con, incidente_id: str) -> str:
    return con.execute("SELECT estado FROM incidentes WHERE id = ?", (incidente_id,)).fetchone()[0]


def _ejecucion(con, incidente_id: str = "INC-101") -> int:
    return db.abrir_ejecucion(
        con,
        Ejecucion(
            incidente_id=incidente_id, modo="pasos", modelo="qwen3-4b", inicio=datetime.now(UTC)
        ),
    )


def _dictamen(incidente: str = "INC-101", **cambios) -> Dictamen:
    datos = {
        "incidente": incidente,
        "app": "Portal RH",
        "severidad": "Alta",
        "causa": "El certificado de auth-svc venció",
        "linea_log": 62,
        "acciones": ["Renovar el certificado", "Seguir RB-PRH-03"],
        "accion_bloqueada": False,
        "confianza": 0.82,
    }
    return Dictamen(**{**datos, **cambios})


# ------------------------------------------------------------------- conexión y esquema


def test_conectar_activa_wal_llaves_y_filas_por_nombre(tmp_path):
    con = db.conectar(str(tmp_path / "estado.db"))
    try:
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert con.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert con.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert con.execute("SELECT 1 AS uno").fetchone()["uno"] == 1
    finally:
        con.close()


def test_crear_esquema_es_idempotente_y_crea_tablas_e_indices():
    con = db.conectar(":memory:")
    db.crear_esquema(con)
    db.crear_esquema(con)
    objetos = {(f["type"], f["name"]) for f in con.execute("SELECT type, name FROM sqlite_master")}
    tablas = {n for t, n in objetos if t == "table"}
    assert {"apps", "incidentes", "ejecuciones", "pasos", "dictamenes", "revisiones"} <= tablas
    assert {"historial", "runbooks_fts"} <= tablas
    indices = {n for t, n in objetos if t == "index"}
    assert {"idx_incidentes_estado", "idx_ejecuciones_incidente", "idx_pasos_ejecucion"} <= indices
    sql_fts = con.execute("SELECT sql FROM sqlite_master WHERE name = 'runbooks_fts'").fetchone()[0]
    assert "fts5" in sql_fts.lower()
    con.close()


def test_el_esquema_acepta_exactamente_los_estados_del_enum(bd):
    sql = db.RUTA_ESQUEMA.read_text(encoding="utf-8")
    bloque = re.search(
        r"estado\s+TEXT NOT NULL DEFAULT 'Nuevo' CHECK \(estado IN \((.*?)\)\)", sql, re.S
    )
    assert bloque is not None
    assert set(re.findall(r"'([^']+)'", bloque.group(1))) == {e.value for e in Estado}
    with pytest.raises(sqlite3.IntegrityError):
        bd.execute("UPDATE incidentes SET estado = 'Inventado' WHERE id = 'INC-101'")


def test_las_llaves_foraneas_se_aplican(bd):
    with pytest.raises(sqlite3.IntegrityError):
        _ejecucion(bd, "INC-999")


# ------------------------------------------------------------------- carga de datos


def test_cargar_semilla_carga_50_apps_y_14_incidentes_nuevos(bd):
    assert db.kpis(bd)["por_estado"]["Nuevo"] == 14
    assert bd.execute("SELECT COUNT(*) FROM apps").fetchone()[0] == 50
    assert bd.execute("SELECT COUNT(*) FROM historial").fetchone()[0] == 48
    assert bd.execute("SELECT COUNT(*) FROM runbooks_fts").fetchone()[0] > 9


def test_cargar_semilla_es_idempotente(bd):
    antes = {
        t: bd.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("apps", "incidentes", "historial", "runbooks_fts")
    }
    devuelto = db.cargar_semilla(bd, DATOS)
    assert devuelto == antes
    assert db.cargar_semilla(bd, DATOS) == antes
    assert devuelto["apps"] == 50
    assert devuelto["incidentes"] == 14


def test_cargar_semilla_no_pisa_el_estado_de_un_incidente(bd):
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    db.cargar_semilla(bd, DATOS)
    assert db.obtener_incidente(bd, "INC-101").estado == Estado.EN_ANALISIS


def test_cargar_semilla_actualiza_el_catalogo_de_apps(bd):
    bd.execute("UPDATE apps SET dueno = 'Otro' WHERE id = 'APP-07'")
    bd.commit()
    db.cargar_semilla(bd, DATOS)
    assert db.obtener_app(bd, "APP-07").dueno == "Equipo Identidad"


# ------------------------------------------------------------------- consultas básicas


def test_obtener_app_por_id_nombre_y_nombre_escrito_a_mano(bd):
    por_id = db.obtener_app(bd, "APP-07")
    assert por_id is not None
    assert por_id.nombre == "Portal RH"
    assert por_id.runbook == "RB-PRH-03"
    assert db.obtener_app(bd, "app-07") == por_id
    assert db.obtener_app(bd, "Portal RH") == por_id
    assert db.obtener_app(bd, "portal de rh") == por_id
    assert db.obtener_app(bd, "Facturacion").id == "APP-01"  # sin acento
    assert db.obtener_app(bd, "facturacion cfdi").id == "APP-01"
    assert db.obtener_app(bd, "sistema de inventario").id == "APP-09"
    assert db.obtener_app(bd, "app viajes").id == "APP-06"


def test_obtener_app_sin_runbook_y_desconocida(bd):
    assert db.obtener_app(bd, "APP-10").runbook is None
    assert db.obtener_app(bd, "Aplicación que no existe") is None
    assert db.obtener_app(bd, "   ") is None


def test_obtener_app_ambigua_devuelve_none(bd):
    # "portal" solo no contiene el nombre completo de ninguna app; "Portal Clientes" y
    # "Portal Proveedores" empatan en palabras, así que no se adivina.
    assert db.obtener_app(bd, "portal clientes proveedores") is None


def test_obtener_incidente_y_listar(bd):
    inc = db.obtener_incidente(bd, "INC-101")
    assert inc.titulo == "Error 502 al iniciar sesión"
    assert inc.estado == Estado.NUEVO
    assert inc.creado_en.tzinfo is not None
    with pytest.raises(KeyError):
        db.obtener_incidente(bd, "INC-999")
    todos = db.listar_incidentes(bd)
    assert [i.id for i in todos][:2] == ["INC-101", "INC-102"]
    assert len(todos) == 14
    assert db.listar_incidentes(bd, Estado.APROBADO) == []
    assert len(db.listar_incidentes(bd, Estado.NUEVO)) == 14


def test_siguiente_nuevo_toma_el_mas_antiguo_y_none_si_no_hay(bd):
    assert db.siguiente_nuevo(bd).id == "INC-101"
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    assert db.siguiente_nuevo(bd).id == "INC-102"
    bd.execute("UPDATE incidentes SET estado = 'Atendido'")
    bd.commit()
    assert db.siguiente_nuevo(bd) is None


# ------------------------------------------------------------------- transiciones


@pytest.mark.parametrize(
    ("desde", "hacia"), list(itertools.product([e.value for e in Estado], repeat=2))
)
def test_cada_par_de_estados(bd, eventos, desde, hacia):
    _fijar_estado(bd, "INC-101", desde)
    if (desde, hacia) in PERMITIDAS:
        db.cambiar_estado(bd, "INC-101", Estado(hacia), "persona", "nota")
        assert _estado(bd, "INC-101") == hacia
        assert eventos == [
            (
                "transicion",
                {
                    "incidente_id": "INC-101",
                    "desde": desde,
                    "hacia": hacia,
                    "actor": "persona",
                    "nota": "nota",
                },
            )
        ]
    else:
        antes = bd.execute("SELECT * FROM incidentes WHERE id = 'INC-101'").fetchone()
        with pytest.raises(db.TransicionInvalida):
            db.cambiar_estado(bd, "INC-101", Estado(hacia), "persona")
        assert tuple(
            bd.execute("SELECT * FROM incidentes WHERE id = 'INC-101'").fetchone()
        ) == tuple(antes)
        assert eventos == []


def test_cambiar_estado_actualiza_la_fecha_y_acepta_texto(bd):
    antes = db.obtener_incidente(bd, "INC-101").actualizado_en
    db.cambiar_estado(bd, "INC-101", "En análisis", "agente")
    inc = db.obtener_incidente(bd, "INC-101")
    assert inc.estado == Estado.EN_ANALISIS
    assert inc.actualizado_en > antes


def test_cambiar_estado_con_incidente_o_estado_inexistente(bd):
    with pytest.raises(KeyError):
        db.cambiar_estado(bd, "INC-999", Estado.EN_ANALISIS, "agente")
    with pytest.raises(db.TransicionInvalida):
        db.cambiar_estado(bd, "INC-101", "Volando", "agente")
    assert _estado(bd, "INC-101") == "Nuevo"


def test_recorrido_completo_de_un_incidente(bd):
    for nuevo in (Estado.EN_ANALISIS, Estado.DIAGNOSTICADO, Estado.APROBADO, Estado.ATENDIDO):
        db.cambiar_estado(bd, "INC-101", nuevo, "x")
    assert db.obtener_incidente(bd, "INC-101").estado == Estado.ATENDIDO


def test_dos_modos_no_toman_el_mismo_incidente(bd):
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "modo-a")
    with pytest.raises(db.TransicionInvalida):
        db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "modo-b")


def test_un_fallo_dentro_de_la_transaccion_no_deja_cambios(bd, monkeypatch):
    def falla(*args, **kwargs):
        raise sqlite3.OperationalError("disco lleno")

    monkeypatch.setattr(db, "_auditar", falla)  # no se llama: la auditoría va tras confirmar
    monkeypatch.setattr(db, "_ahora", falla)  # revienta justo en el UPDATE
    with pytest.raises(sqlite3.OperationalError):
        db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    assert not bd.in_transaction
    assert _estado(bd, "INC-101") == "Nuevo"


def test_la_transicion_queda_en_la_auditoria(bd):
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    assert _estado(bd, "INC-101") == "En análisis"
    ultima = auditoria.leer("transicion")[-1]
    assert ultima["incidente_id"] == "INC-101"
    assert ultima["datos"]["hacia"] == "En análisis"


def test_la_transicion_no_depende_de_la_auditoria(bd, monkeypatch):
    monkeypatch.setattr(auditoria, "registrar", lambda evento, **datos: None)
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    assert _estado(bd, "INC-101") == "En análisis"


def test_una_auditoria_que_falla_no_deshace_la_transicion(bd, monkeypatch):
    def falla(evento, **datos):
        raise OSError("sin disco")

    monkeypatch.setattr(auditoria, "registrar", falla)
    db.cambiar_estado(bd, "INC-101", Estado.EN_ANALISIS, "agente")
    assert _estado(bd, "INC-101") == "En análisis"


def test_recuperar_en_analisis(bd, eventos):
    assert db.recuperar_en_analisis(bd) == 0
    for inc in ("INC-101", "INC-103"):
        db.cambiar_estado(bd, inc, Estado.EN_ANALISIS, "agente")
    abierta = _ejecucion(bd, "INC-101")
    db.cambiar_estado(bd, "INC-102", Estado.EN_ANALISIS, "agente")
    db.cambiar_estado(bd, "INC-102", Estado.DIAGNOSTICADO, "agente")
    eventos.clear()

    assert db.recuperar_en_analisis(bd) == 2
    assert _estado(bd, "INC-101") == "Nuevo"
    assert _estado(bd, "INC-103") == "Nuevo"
    assert _estado(bd, "INC-102") == "Diagnosticado"
    cerrada = bd.execute("SELECT fin, estado FROM ejecuciones WHERE id = ?", (abierta,)).fetchone()
    assert cerrada["fin"] is not None
    assert cerrada["estado"] == "Error"
    assert [(e, d["incidente_id"], d["hacia"]) for e, d in eventos] == [
        ("transicion", "INC-101", "Nuevo"),
        ("transicion", "INC-103", "Nuevo"),
    ]
    assert db.recuperar_en_analisis(bd) == 0


# ------------------------------------------------------------------- ejecuciones y pasos


def test_abrir_y_cerrar_ejecucion(bd):
    ej_id = _ejecucion(bd)
    fila = bd.execute("SELECT * FROM ejecuciones WHERE id = ?", (ej_id,)).fetchone()
    assert fila["precision"] == "INT4"
    assert fila["dispositivo"] == "CPU"
    assert fila["fin"] is None

    db.cerrar_ejecucion(
        bd,
        ej_id,
        estado=Estado.DIAGNOSTICADO,
        ttft_ms=900,
        tokens_por_s=7.5,
        tokens_generados=210,
        latencia_ms=31000,
        cpu_pct=88.5,
        ram_mb=4300.0,
        json_valido=True,
    )
    fila = bd.execute("SELECT * FROM ejecuciones WHERE id = ?", (ej_id,)).fetchone()
    assert fila["fin"] is not None
    assert fila["estado"] == "Diagnosticado"
    assert fila["ttft_ms"] == 900
    assert fila["tokens_por_s"] == 7.5
    assert fila["json_valido"] == 1


def test_cerrar_ejecucion_respeta_el_fin_dado_y_valida_campos(bd):
    ej_id = _ejecucion(bd)
    fin = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
    db.cerrar_ejecucion(bd, ej_id, fin=fin, json_valido=False)
    fila = bd.execute("SELECT fin, json_valido FROM ejecuciones WHERE id = ?", (ej_id,)).fetchone()
    assert fila["fin"] == fin.isoformat()
    assert fila["json_valido"] == 0
    with pytest.raises(ValueError, match="desconocidos"):
        db.cerrar_ejecucion(bd, ej_id, id=5)
    with pytest.raises(ValueError):
        db.cerrar_ejecucion(bd, ej_id, **{"estado = 'x' --": 1})
    with pytest.raises(KeyError):
        db.cerrar_ejecucion(bd, 9999, latencia_ms=1)


def test_registrar_y_leer_pasos(bd):
    primera = _ejecucion(bd, "INC-101")
    otra = _ejecucion(bd, "INC-102")
    ts = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
    for ej, n, herramienta in ((primera, 2, "revisar_logs"), (primera, 1, "leer_incidente")):
        db.registrar_paso(
            bd,
            Paso(
                ejecucion_id=ej,
                n=n,
                herramienta=herramienta,
                argumentos={"incidente_id": "INC-101", "nota": "señal áéí"},
                resumen_resultado="x" * 800,
                permitido=n == 1,
                duracion_ms=12,
                ts=ts,
            ),
        )
    db.registrar_paso(
        bd,
        Paso(
            ejecucion_id=otra,
            n=1,
            herramienta="buscar_kb",
            argumentos={},
            resumen_resultado="",
            permitido=True,
            duracion_ms=1,
            ts=ts,
        ),
    )
    pasos = db.pasos_de(bd, "INC-101")
    assert [(p.n, p.herramienta) for p in pasos] == [(1, "leer_incidente"), (2, "revisar_logs")]
    assert pasos[0].permitido is True
    assert pasos[1].permitido is False
    assert pasos[0].argumentos == {"incidente_id": "INC-101", "nota": "señal áéí"}
    assert len(pasos[0].resumen_resultado) == 500
    assert pasos[0].ts == ts
    assert [p.herramienta for p in db.pasos_de(bd, "INC-102")] == ["buscar_kb"]
    assert db.pasos_de(bd, "INC-103") == []


# ------------------------------------------------------------------- dictámenes y revisiones


def test_guardar_y_leer_ultimo_dictamen(bd):
    assert db.ultimo_dictamen(bd, "INC-101") is None
    ej = _ejecucion(bd)
    primero = db.guardar_dictamen(
        bd,
        ej,
        _dictamen(confianza=0.4),
        ResultadoRevision(requiere_humano=True, motivo="confianza"),
    )
    segundo = db.guardar_dictamen(
        bd, ej, _dictamen(linea_log=None), ResultadoRevision(requiere_humano=False)
    )
    assert segundo > primero
    d, r = db.ultimo_dictamen(bd, "INC-101")
    assert d == _dictamen(linea_log=None)
    assert r == ResultadoRevision(requiere_humano=False, motivo=None)
    assert db.ultimo_dictamen(bd, "INC-102") is None


def test_dictamen_conserva_acciones_bloqueadas_y_requiere_humano(bd):
    ej = _ejecucion(bd)
    d = _dictamen(accion_bloqueada=True, acciones=["Reiniciar el servidor"])
    r = ResultadoRevision(requiere_humano=True, motivo="accion_bloqueada")
    db.guardar_dictamen(bd, ej, d, r)
    assert db.ultimo_dictamen(bd, "INC-101") == (d, r)


def test_dictamen_con_ejecucion_inexistente_falla(bd):
    with pytest.raises(sqlite3.IntegrityError):
        db.guardar_dictamen(bd, 9999, _dictamen(), ResultadoRevision(requiere_humano=False))


def test_registrar_revision(bd):
    ej = _ejecucion(bd)
    dictamen_id = db.guardar_dictamen(
        bd, ej, _dictamen(), ResultadoRevision(requiere_humano=True, motivo="severidad")
    )
    db.registrar_revision(bd, dictamen_id, "ana", "Corregido", "Cambié la causa")
    db.registrar_revision(bd, dictamen_id, "ana", "Aprobado")
    filas = bd.execute("SELECT * FROM revisiones ORDER BY id").fetchall()
    assert [(f["revisor"], f["decision"], f["comentario"]) for f in filas] == [
        ("ana", "Corregido", "Cambié la causa"),
        ("ana", "Aprobado", ""),
    ]
    with pytest.raises(ValueError):
        db.registrar_revision(bd, dictamen_id, "ana", "Quizá")
    with pytest.raises(sqlite3.IntegrityError):
        db.registrar_revision(bd, 9999, "ana", "Aprobado")


# ------------------------------------------------------------------- búsquedas


def test_buscar_runbooks_encuentra_la_seccion_correcta(bd):
    res = db.buscar_runbooks(bd, "502 auth-svc certificado TLS vencido")
    assert 1 <= len(res) <= 3
    assert res[0]["runbook"] == "RB-PRH-03"
    assert res[0]["app"] == "Portal RH"
    assert "auth-svc" in res[0]["fragmento"]
    assert not res[0]["titulo"].startswith("RB-")
    assert res == sorted(res, key=lambda r: -r["puntaje"])


def test_buscar_runbooks_ignora_acentos_y_respeta_el_limite(bd):
    assert db.buscar_runbooks(bd, "Facturacion timbrar", limite=1)[0]["runbook"] == "RB-FAC-01"
    assert len(db.buscar_runbooks(bd, "error servicio", limite=2)) <= 2
    assert db.buscar_runbooks(bd, "error servicio", limite=0) == []


@pytest.mark.parametrize(
    "consulta",
    [
        '"',
        'a" OR "b',
        "NEAR(a b)",
        "titulo:foo*",
        "AND OR NOT",
        "); DROP TABLE apps; --",
        "   ",
        "",
    ],
)
def test_buscar_runbooks_no_se_rompe_con_sintaxis_de_fts(bd, consulta):
    assert isinstance(db.buscar_runbooks(bd, consulta), list)
    assert bd.execute("SELECT COUNT(*) FROM apps").fetchone()[0] == 50


def test_buscar_runbooks_sin_coincidencias(bd):
    assert db.buscar_runbooks(bd, "zzzzqqqq") == []


def test_historial_app(bd):
    por_nombre = db.historial_app(bd, "Portal RH")
    assert 1 <= len(por_nombre) <= 5
    assert {h["app"] for h in por_nombre} == {"Portal RH"}
    assert set(por_nombre[0]) == {"incidente_id", "app", "resumen", "solucion", "fecha"}
    assert [h["fecha"] for h in por_nombre] == sorted(
        (h["fecha"] for h in por_nombre), reverse=True
    )
    assert db.historial_app(bd, "APP-07") == por_nombre
    assert db.historial_app(bd, "portal de rh") == por_nombre
    assert len(db.historial_app(bd, "Portal RH", limite=1)) == 1
    assert db.historial_app(bd, "Portal RH", limite=0) == []
    assert db.historial_app(bd, "App que no existe") == []


# ------------------------------------------------------------------- KPIs


def test_kpis(bd):
    k = db.kpis(bd)
    assert k["total"] == 14
    assert k["bandeja_humana"] == 0
    assert set(k["por_estado"]) == {e.value for e in Estado}
    assert k["por_estado"]["Nuevo"] == 14
    assert k["por_estado"]["Atendido"] == 0

    for inc, final in (("INC-101", Estado.REQUIERE_HUMANO), ("INC-102", Estado.DIAGNOSTICADO)):
        db.cambiar_estado(bd, inc, Estado.EN_ANALISIS, "agente")
        db.cambiar_estado(bd, inc, final, "agente")
    db.cambiar_estado(bd, "INC-103", Estado.EN_ANALISIS, "agente")
    k = db.kpis(bd)
    assert k["por_estado"]["Nuevo"] == 11
    assert k["por_estado"]["En análisis"] == 1
    assert k["bandeja_humana"] == 2
    assert k["requieren_humano"] == 1
    assert k["total"] == 14


# ------------------------------------------------------------------- WAL y dos conexiones


def test_una_conexion_escribe_y_otra_lee_en_wal(tmp_path):
    ruta = str(tmp_path / "estado.db")
    escritor = db.conectar(ruta)
    db.cargar_semilla(escritor, DATOS)
    lector = db.conectar(ruta)
    try:
        assert lector.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.kpis(lector)["por_estado"]["Nuevo"] == 14

        # El escritor deja una transacción abierta: el lector sigue viendo lo confirmado.
        escritor.execute("BEGIN IMMEDIATE")
        escritor.execute("UPDATE incidentes SET estado = 'En análisis' WHERE id = 'INC-101'")
        assert db.obtener_incidente(lector, "INC-101").estado == Estado.NUEVO
        escritor.commit()
        assert db.obtener_incidente(lector, "INC-101").estado == Estado.EN_ANALISIS

        # Y los cambios por la API también se ven de inmediato en la otra conexión.
        db.cambiar_estado(escritor, "INC-101", Estado.DIAGNOSTICADO, "agente")
        assert db.obtener_incidente(lector, "INC-101").estado == Estado.DIAGNOSTICADO
        assert db.siguiente_nuevo(lector).id == "INC-102"
    finally:
        lector.close()
        escritor.close()


def test_dos_conexiones_no_toman_el_mismo_incidente(tmp_path):
    ruta = str(tmp_path / "estado.db")
    a = db.conectar(ruta)
    db.cargar_semilla(a, DATOS)
    b = db.conectar(ruta)
    try:
        inc = db.siguiente_nuevo(a)
        assert db.siguiente_nuevo(b).id == inc.id
        db.cambiar_estado(a, inc.id, Estado.EN_ANALISIS, "modo-a")
        with pytest.raises(db.TransicionInvalida):
            db.cambiar_estado(b, inc.id, Estado.EN_ANALISIS, "modo-b")
    finally:
        a.close()
        b.close()


# ------------------------------------------------------------------- scripts/cargar_datos.py


def _cargar_script():
    spec = importlib.util.spec_from_file_location(
        "cargar_datos", RAIZ / "scripts" / "cargar_datos.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_script_cargar_datos_crea_estado_db(tmp_path, capsys):
    ruta = str(tmp_path / "estado.db")
    script = _cargar_script()
    assert script.main(["--ruta", ruta, "--datos", DATOS]) == 0
    salida = capsys.readouterr().out
    assert "apps: 50" in salida
    assert "incidentes en Nuevo: 14" in salida

    con = db.conectar(ruta)
    db.cambiar_estado(con, "INC-101", Estado.EN_ANALISIS, "agente")
    con.close()

    assert script.main(["--ruta", ruta, "--datos", DATOS]) == 0  # no pisa el avance
    assert "incidentes en Nuevo: 13" in capsys.readouterr().out
    assert script.main(["--ruta", ruta, "--datos", DATOS, "--reiniciar"]) == 0
    assert "incidentes en Nuevo: 14" in capsys.readouterr().out
