"""Pruebas del tablero Streamlit (F-09) con AppTest, base temporal y ClienteFalso."""

from __future__ import annotations

import json
import shutil
import threading
from contextlib import closing
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app import db, llm, metricas, tablero
from app.esquemas import Estado
from app.politicas import cargar_politicas
from pruebas.dobles import ClienteFalso

RAIZ = Path(__file__).resolve().parents[1]


def _respuesta_valida(
    incidente: str = "INC-101",
    app: str = "Portal RH",
    severidad: str = "Alta",
    linea_log: int | None = 62,
    confianza: float = 0.92,
) -> dict:
    propuesta = {
        "incidente": incidente,
        "app": app,
        "severidad": severidad,
        "causa": "El certificado TLS del servicio de autenticación venció.",
        "linea_log": linea_log,
        "acciones": ["Renovar el certificado TLS según RB-PRH-03"],
        "confianza": confianza,
    }
    return {
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "proponer_accion", "arguments": json.dumps(propuesta)},
            }
        ],
        "ttft_ms": 120,
        "tokens_generados": 45,
        "latencia_ms": 850,
    }


@pytest.fixture
def entorno_tablero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Prepara una copia aislada de datos, políticas y SQLite para AppTest."""
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    shutil.copytree(RAIZ / "politicas", tmp_path / "politicas")
    (tmp_path / "salidas").mkdir()

    db_ruta = tmp_path / "estado.db"
    with closing(db.conectar(str(db_ruta))) as con:
        db.cargar_semilla(con, str(tmp_path / "datos"))

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_RUTA", str(db_ruta))
    monkeypatch.setenv("REVISOR", "revisor-prueba")
    monkeypatch.setattr(
        metricas,
        "instantanea",
        lambda: {
            "cpu_pct": 18.5,
            "ram_usada_gb": 12.4,
            "ram_total_gb": 32.0,
            "ovms": {"cpu_pct": 4.2, "ram_mb": 3480.0},
            "gpu": "no usada",
            "npu": "no disponible",
            "modelo": "qwen3-4b",
            "precision": "INT4",
            "dispositivo": "CPU",
        },
    )
    st.cache_resource.clear()
    yield tmp_path
    _esperar_hilo()
    st.cache_resource.clear()


def _esperar_hilo() -> None:
    for hilo in threading.enumerate():
        if hilo.name.startswith("gestor-modo-"):
            hilo.join(timeout=5)


def test_carga_inicial_y_seleccion_inc_101(entorno_tablero: Path) -> None:
    """Carga el tablero, selecciona INC-101 y muestra el detalle con log redactado."""
    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert not at.exception

    boton_101 = next(b for b in at.button if b.key == "sel_INC-101")
    boton_101.click().run()
    assert not at.exception
    assert at.session_state["incidente_sel"] == "INC-101"

    bloques_codigo = "\n".join(c.value for c in at.code)
    assert "TLS" in bloques_codigo or "certificate" in bloques_codigo
    assert "@empresa-demo.mx" not in bloques_codigo
    assert "[REDACTADO:" in bloques_codigo


def test_paso_siguiente_y_aprobar_inc_101(
    entorno_tablero: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Procesa INC-101 con ClienteFalso, aprueba en bandeja y crea salidas/INC-101.json."""
    cliente = ClienteFalso([_respuesta_valida()])
    monkeypatch.setattr(llm, "ClienteLLM", lambda *_a, **_kw: cliente)

    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert not at.exception

    btn_go = next(b for b in at.button if b.key == "btn_go")
    btn_go.click().run()
    assert not at.exception
    _esperar_hilo()

    at.run()
    assert not at.exception

    with closing(db.conectar(str(entorno_tablero / "estado.db"))) as con:
        inc = db.obtener_incidente(con, "INC-101")
        assert inc.estado == Estado.REQUIERE_HUMANO

    btn_aprobar = next(b for b in at.button if b.key == "aprobar_INC-101")
    btn_aprobar.click().run()
    assert not at.exception

    salida = entorno_tablero / "salidas" / "INC-101.json"
    assert salida.is_file()
    datos = json.loads(salida.read_text(encoding="utf-8"))
    assert datos["incidente"] == "INC-101"
    assert datos["decision"] == "Aprobado"
    assert datos["revisor"] == "revisor-prueba"
    assert datos["requiere_humano"] is True
    assert datos["motivo_revision"] == "severidad"

    with closing(db.conectar(str(entorno_tablero / "estado.db"))) as con:
        assert db.obtener_incidente(con, "INC-101").estado == Estado.APROBADO


def test_corregir_y_rechazar_en_bandeja(
    entorno_tablero: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Corregir guarda salidas/INC-101.json con Corregido; Rechazar no escribe salida."""
    cliente = ClienteFalso(
        [
            _respuesta_valida("INC-101", "Portal RH", "Alta", 62, 0.90),
            _respuesta_valida("INC-102", "Facturación", "Media", 71, 0.55),
        ]
    )
    monkeypatch.setattr(llm, "ClienteLLM", lambda *_a, **_kw: cliente)

    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    for _ in range(2):
        next(b for b in at.button if b.key == "btn_go").click().run()
        _esperar_hilo()
        at.run()

    # Corregir INC-101
    next(b for b in at.button if b.key == "corregir_INC-101").click().run()
    next(t for t in at.text_area if t.key == "ed_causa_INC-101").set_value(
        "Certificado TLS vencido en auth-svc."
    )
    next(t for t in at.text_input if t.key == "ed_com_INC-101").set_value("Validado con ops")
    next(b for b in at.button if b.key == "guardar_INC-101").click().run()
    assert not at.exception

    salida_101 = json.loads(
        (entorno_tablero / "salidas" / "INC-101.json").read_text(encoding="utf-8")
    )
    assert salida_101["decision"] == "Corregido"
    assert salida_101["causa"] == "Certificado TLS vencido en auth-svc."

    # Rechazar INC-102
    next(b for b in at.button if b.key == "rechazar_INC-102").click().run()
    assert not at.exception
    assert not (entorno_tablero / "salidas" / "INC-102.json").exists()
    with closing(db.conectar(str(entorno_tablero / "estado.db"))) as con:
        assert db.obtener_incidente(con, "INC-102").estado == Estado.RECHAZADO


def test_selector_dia_noche_y_preferencias(entorno_tablero: Path) -> None:
    """El selector de luna y sol persiste la preferencia en salidas/preferencias.json."""
    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert not at.exception

    next(b for b in at.button if b.key == "btn_tema_dia").click().run()
    assert not at.exception
    assert tablero.cargar_preferencias() == {"tema": "dia"}

    # Reinstancia la app y verifica que carga en modo día
    at2 = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert at2.session_state["tema"] == "dia"

    next(b for b in at2.button if b.key == "btn_tema_noche").click().run()
    assert tablero.cargar_preferencias() == {"tema": "noche"}


def test_cambios_de_politica_y_agregar_incidente(entorno_tablero: Path) -> None:
    """Los controles actualizan politicas/ajustable.yaml y Agregar incidente inserta en SQLite."""
    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert not at.exception

    next(s for s in at.selectbox if s.key == "ctrl_modo").select("intervalos").run()
    next(n for n in at.number_input if n.key == "ctrl_cada_n").set_value(10).run()
    next(n for n in at.number_input if n.key == "ctrl_lote_k").set_value(2).run()
    next(s for s in at.slider if s.key == "ctrl_umbral").set_value(0.8).run()
    next(s for s in at.selectbox if s.key == "ctrl_modelo").select("qwen3-1.7b").run()

    pol = cargar_politicas()
    assert pol.modo == "intervalos"
    assert pol.intervalo_s == 10
    assert pol.lote == 2
    assert pol.umbral_confianza == 0.8
    assert pol.modelo_activo == "qwen3-1.7b"

    # Agregar incidente sintético
    next(b for b in at.button if b.key == "btn_agregar_toggle").click().run()
    at.text_input[0].set_value("Error 503 de prueba")
    at.text_area[0].set_value("Falla sintética agregada desde el tablero.")
    next(b for b in at.button if b.label == "Crear incidente").click().run()
    assert not at.exception

    with closing(db.conectar(str(entorno_tablero / "estado.db"))) as con:
        inc_115 = db.obtener_incidente(con, "INC-115")
        assert inc_115.estado == Estado.NUEVO
        assert inc_115.titulo == "Error 503 de prueba"


def test_dialogo_ver_log_y_pausa_piloto(
    entorno_tablero: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El botón Ver log abre el diálogo y la pausa detiene el piloto tras el caso en curso."""
    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    next(b for b in at.button if b.key == "row_log_INC-101").click().run()
    assert not at.exception

    # Prueba pausa del piloto entre incidentes con un cliente bloqueante
    en_curso = threading.Event()
    continuar = threading.Event()
    cliente = ClienteFalso([_respuesta_valida()])
    orig_chat = cliente.chat

    def chat_lento(*args, **kwargs) -> dict:
        en_curso.set()
        assert continuar.wait(5)
        return orig_chat(*args, **kwargs)

    monkeypatch.setattr(cliente, "chat", chat_lento)
    ctrl = tablero.ControladorModos()
    assert ctrl.iniciar(
        "piloto",
        str(entorno_tablero / "estado.db"),
        cargar_politicas(),
        lambda _p: cliente,
    )
    assert en_curso.wait(5)
    ctrl.pausar()
    assert ctrl.estado_vista()["pausando"] is True
    continuar.set()
    ctrl.hilo.join(timeout=5)
    estado = ctrl.estado_vista()
    assert estado["corriendo"] is False
    assert estado["ultimos_procesados"] == ["INC-101"]

    with closing(db.conectar(str(entorno_tablero / "estado.db"))) as con:
        assert db.obtener_incidente(con, "INC-102").estado == Estado.NUEVO


def test_filtro_busqueda_atendido_y_reintento(entorno_tablero: Path) -> None:
    """Filtra por estado/búsqueda, marca atendido un Aprobado y reintenta un Error."""
    db_ruta = str(entorno_tablero / "estado.db")
    with closing(db.conectar(db_ruta)) as con:
        db.cambiar_estado(con, "INC-101", Estado.EN_ANALISIS, "agente")
        db.cambiar_estado(con, "INC-101", Estado.DIAGNOSTICADO, "agente")
        db.cambiar_estado(con, "INC-101", Estado.APROBADO, "revisor")
        db.cambiar_estado(con, "INC-102", Estado.EN_ANALISIS, "agente")
        db.cambiar_estado(con, "INC-102", Estado.ERROR, "agente", nota="timeout")

    at = AppTest.from_file(str(RAIZ / "app" / "tablero.py"), default_timeout=10).run()
    assert not at.exception

    # Marcar atendido sobre INC-101
    next(b for b in at.button if b.key == "sel_INC-101").click().run()
    next(b for b in at.button if b.key == "btn_atender").click().run()
    assert not at.exception

    # Filtrar por Error, buscar INC-102 y reintentar
    next(s for s in at.selectbox if s.key == "filtro_estado").select("Error").run()
    next(t for t in at.text_input if t.key == "busqueda_incidente").set_value("INC-102").run()
    next(b for b in at.button if b.key == "sel_INC-102").click().run()
    next(b for b in at.button if b.key == "btn_reintentar").click().run()
    assert not at.exception

    with closing(db.conectar(db_ruta)) as con:
        assert db.obtener_incidente(con, "INC-101").estado == Estado.ATENDIDO
        assert db.obtener_incidente(con, "INC-102").estado == Estado.NUEVO


def test_sin_recursos_externos_y_accesibilidad_css() -> None:
    """El tablero no referencia CDNs ni fuentes externas y exige controles de 44 px."""
    css = (RAIZ / "app" / "estilo.css").read_text(encoding="utf-8")
    codigo = (RAIZ / "app" / "tablero.py").read_text(encoding="utf-8")
    script = (RAIZ / "scripts" / "iniciar_tablero.sh").read_text(encoding="utf-8")

    for contenido in (css, codigo, script):
        assert "fonts.googleapis.com" not in contenido
        assert "fonts.gstatic.com" not in contenido
        assert "cdn." not in contenido
        assert "0.0.0.0" not in contenido

    assert "min-height: 44px" in css
    assert ":focus-visible" in css
    assert "--server.address 127.0.0.1" in script
    assert "--server.port 8501" in script
    assert "--browser.gatherUsageStats false" in script


def test_texto_del_modelo_no_se_interpreta_como_markdown() -> None:
    """Una imagen en un log o en el dictamen no debe hacer que el navegador pida su URL."""
    malo = "causa\n\n![x](http://localhost:9/marca.png) `a` <img src=x>"
    seguro = tablero._plano(malo)
    assert "![" not in seguro and "](" not in seguro and "`" not in seguro
    assert "<img" not in seguro and "\n" not in seguro


def test_el_lote_siguiente_espera_el_intervalo(monkeypatch: pytest.MonkeyPatch) -> None:
    reloj = [100.0]
    monkeypatch.setattr(tablero.time, "monotonic", lambda: reloj[0])
    ctrl = tablero.ControladorModos()
    ctrl.inicio_lote = 100.0
    assert not ctrl.toca_lote(5)
    reloj[0] = 105.0
    assert ctrl.toca_lote(5)
