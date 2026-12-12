"""Tablero local en Streamlit para el Gestor IA de Incidentes (F-09).

Reproduce ``docs/maqueta/index.html`` sobre SQLite, políticas, métricas y modos locales.
No carga recursos externos ni abre conexiones fuera de loopback (``app/__init__.py``).
"""

from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import streamlit as st

_RAIZ = Path(__file__).resolve().parents[1]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from app import auditoria, db, herramientas, llm, metricas, modos  # noqa: E402
from app.config import cargar_config  # noqa: E402
from app.esquemas import (  # noqa: E402
    Decision,
    Dictamen,
    Estado,
    Incidente,
    Modo,
    ResultadoRevision,
    Severidad,
)
from app.politicas import (  # noqa: E402
    MODELOS_CONOCIDOS,
    Politicas,
    cargar_politicas,
    guardar_ajustable,
)
from app.redaccion import redactar  # noqa: E402

_RUTA_CSS = Path(__file__).with_name("estilo.css")
_MODOS_ETIQUETA: dict[Modo, str] = {
    "pasos": "Por pasos",
    "intervalos": "Por intervalos",
    "piloto": "Piloto automático",
}
_MOTIVOS_TEXTO: dict[str, str] = {
    "severidad": "severidad alta",
    "confianza": "confianza por debajo del umbral",
    "accion_bloqueada": "la acción toca producción y la política bloqueada pide aprobación",
    "cita_invalida": "la línea citada no apareció en el log enviado al modelo",
    "json_invalido": "el modelo no entregó un dictamen JSON válido",
    "error": "fallo de ejecución del agente o del servidor OVMS",
}
_CHIPS_CLASE: dict[str, str] = {
    Estado.NUEVO.value: "chip-Nuevo",
    Estado.EN_ANALISIS.value: "chip-Analisis",
    Estado.DIAGNOSTICADO.value: "chip-Diagnosticado",
    Estado.REQUIERE_HUMANO.value: "chip-Humano",
    Estado.APROBADO.value: "chip-Aprobado",
    Estado.CORREGIDO.value: "chip-Corregido",
    Estado.RECHAZADO.value: "chip-Rechazado",
    Estado.ATENDIDO.value: "chip-Atendido",
    Estado.ERROR.value: "chip-Error",
}
_COLORES_MEDIDOR: dict[str, str] = {
    Estado.NUEVO.value: "var(--line)",
    Estado.EN_ANALISIS.value: "var(--accs)",
    Estado.DIAGNOSTICADO.value: "var(--dark)",
    Estado.REQUIERE_HUMANO.value: "var(--acc)",
    Estado.APROBADO.value: "#38bdf8",
    Estado.CORREGIDO.value: "#818cf8",
    Estado.ATENDIDO.value: "var(--mut)",
    Estado.RECHAZADO.value: "transparent",
    Estado.ERROR.value: "#ef4444",
}
_ESTADOS_FILTRO: tuple[str, ...] = ("Todos", *(e.value for e in Estado))
_RE_FOLIO = re.compile(r"^INC-\d+$")
_RE_ARCHIVO_LOG = re.compile(r"^[A-Za-z0-9._-]+$")


# --------------------------------------------------------------------------- preferencias y CSS


def _ruta_preferencias() -> Path:
    return Path("salidas/preferencias.json")


def cargar_preferencias(ruta: Path | None = None) -> dict[str, str]:
    """Lee el tema guardado (RF-16); por omisión usa ``noche``."""
    destino = ruta or _ruta_preferencias()
    if not destino.is_file():
        return {"tema": "noche"}
    try:
        datos = json.loads(destino.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"tema": "noche"}
    tema = datos.get("tema") if isinstance(datos, dict) else None
    return {"tema": tema if tema in {"noche", "dia"} else "noche"}


def guardar_preferencias(tema: str, ruta: Path | None = None) -> None:
    """Persiste la preferencia de tema día/noche en ``salidas/preferencias.json``."""
    if tema not in {"noche", "dia"}:
        raise ValueError(f"Tema desconocido: {tema!r}")
    destino = ruta or _ruta_preferencias()
    destino.parent.mkdir(parents=True, exist_ok=True)
    contenido = json.dumps({"tema": tema}, ensure_ascii=False, indent=2) + "\n"
    fd, temporal = tempfile.mkstemp(dir=destino.parent, prefix=".prefs-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as archivo:
            archivo.write(contenido)
        os.replace(temporal, destino)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


def _inyectar_estilos(tema: str) -> None:
    css = _RUTA_CSS.read_text(encoding="utf-8") if _RUTA_CSS.is_file() else ""
    extra_dia = ""
    if tema == "dia":
        extra_dia = (
            "\n:root{color-scheme:light;--bg:#eef3fa;--card:#ffffff;--ink:#0b1526;"
            "--mut:#51607a;--line:#cdd7e6;--acc:#d9531a;--accs:#ffe6d9;--dark:#0a6fa8;"
            "--on:#ffffff;--hov:#e4ecf7;--pre:#f3f7fc;--ok:#0a7a4a;}"
            "\n.stApp{background-image:radial-gradient(1px 1px at 23px 41px,#0a6fa822,"
            "transparent 60%),radial-gradient(1px 1px at 151px 113px,#0a6fa818,transparent 60%),"
            "radial-gradient(900px 500px at 85% -10%,#cfe3f7,transparent 70%)!important;"
            "background-size:320px 300px,320px 300px,100% 100%!important;}"
        )
        st.markdown(
            '<span id="gestor-tema-dia" style="display:none"></span>',
            unsafe_allow_html=True,
        )
    st.markdown(f"<style>{css}{extra_dia}</style>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- datos y salida


_SIGNOS_MARKDOWN = str.maketrans({c: f"&#{ord(c)};" for c in "\\`*_[]!$~"})


def _esc(texto: Any) -> str:
    """Deja el texto como literal en HTML y en Markdown.

    Sin esto, una imagen Markdown escrita en un log, un ticket o una respuesta del modelo haría
    que el navegador pida su URL. Los saltos de línea se unen para que no cierre el bloque HTML.
    """
    unido = " ".join(str(texto).split())
    return html.escape(unido, quote=True).translate(_SIGNOS_MARKDOWN)


def _plano(texto: str) -> str:
    """Texto libre redactado y sin formato, para mostrarlo con `st.markdown` o similares."""
    return _esc(redactar(texto)[0])


def _crear_cliente(politicas: Politicas) -> llm.ClienteLLM:
    cfg = cargar_config()
    return llm.ClienteLLM(url=cfg["OVMS_URL"], modelo=politicas.modelo_activo)


def _ultimo_dictamen_con_id(
    con: sqlite3.Connection, incidente_id: str
) -> tuple[int, Dictamen, ResultadoRevision] | None:
    par = db.ultimo_dictamen(con, incidente_id)
    if par is None:
        return None
    fila = con.execute(
        "SELECT id FROM dictamenes WHERE incidente_id = ? ORDER BY id DESC LIMIT 1",
        (incidente_id,),
    ).fetchone()
    if fila is None:
        return None
    return int(fila["id"]), par[0], par[1]


def _ultima_ejecucion(
    con: sqlite3.Connection, incidente_id: str | None = None
) -> dict[str, Any] | None:
    if incidente_id is None:
        fila = con.execute(
            "SELECT * FROM ejecuciones WHERE fin IS NOT NULL ORDER BY id DESC LIMIT 1"
        ).fetchone()
    else:
        fila = con.execute(
            "SELECT * FROM ejecuciones WHERE incidente_id = ? ORDER BY id DESC LIMIT 1",
            (incidente_id,),
        ).fetchone()
    return dict(fila) if fila is not None else None


def _todos_dictamenes_resumen(
    con: sqlite3.Connection,
) -> dict[str, tuple[Dictamen, ResultadoRevision]]:
    filas = con.execute(
        """
        SELECT d.*
        FROM dictamenes d
        JOIN (
            SELECT incidente_id, MAX(id) AS max_id
            FROM dictamenes
            GROUP BY incidente_id
        ) ult ON ult.max_id = d.id
        """
    ).fetchall()
    resultado: dict[str, tuple[Dictamen, ResultadoRevision]] = {}
    for f in filas:
        d = Dictamen(
            incidente=f["incidente_id"],
            app=f["app"],
            severidad=f["severidad"],
            causa=f["causa"],
            linea_log=f["linea_log_citada"],
            acciones=json.loads(f["acciones"]),
            accion_bloqueada=bool(f["accion_bloqueada"]),
            confianza=f["confianza"],
        )
        r = ResultadoRevision(requiere_humano=bool(f["requiere_humano"]), motivo=f["motivo"])
        resultado[f["incidente_id"]] = (d, r)
    return resultado


def _log_redactado(con: sqlite3.Connection, incidente_id: str) -> str:
    try:
        res = herramientas.revisar_logs(con, incidente_id, desde=1, max_lineas=400)
    except Exception:
        return "Log no disponible para este incidente."
    lineas = res.get("lineas", [])
    if not lineas:
        return "El archivo de log está vacío."
    return "\n".join(f"{linea['n']:>3}: {linea['texto']}" for linea in lineas)


def _escribir_dictamen_salida(
    incidente_id: str,
    dictamen: Dictamen,
    revision: ResultadoRevision,
    decision: Decision,
    revisor: str,
    comentario: str,
) -> Path:
    """Guarda el dictamen aprobado o corregido en ``salidas/INC-xxx.json`` (RF-15)."""
    if not _RE_FOLIO.fullmatch(incidente_id):
        raise ValueError(f"Folio inválido para salida: {incidente_id!r}")
    carpeta = Path("salidas").resolve()
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = (carpeta / f"{incidente_id}.json").resolve()
    if not destino.is_relative_to(carpeta):
        raise ValueError("Ruta fuera de salidas/")

    causa_limpia = redactar(dictamen.causa)[0]
    acciones_limpias = [redactar(a)[0] for a in dictamen.acciones]
    comentario_limpio = redactar(comentario)[0]
    carga = {
        "incidente": dictamen.incidente,
        "app": redactar(dictamen.app)[0],
        "severidad": dictamen.severidad,
        "causa": causa_limpia,
        "linea_log": dictamen.linea_log,
        "acciones": acciones_limpias,
        "accion_bloqueada": dictamen.accion_bloqueada,
        "confianza": dictamen.confianza,
        "requiere_humano": revision.requiere_humano,
        "motivo_revision": revision.motivo,
        "decision": decision,
        "revisor": revisor,
        "comentario": comentario_limpio,
        "decidido_en": datetime.now(UTC).isoformat(),
    }
    texto = json.dumps(carga, ensure_ascii=False, indent=2) + "\n"
    fd, temporal = tempfile.mkstemp(dir=carpeta, prefix=f".{incidente_id}-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as archivo:
            archivo.write(texto)
        os.replace(temporal, destino)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise
    return destino


def _decidir_incidente(
    con: sqlite3.Connection,
    incidente_id: str,
    decision: Decision,
    revisor: str,
    comentario: str = "",
    causa_editada: str | None = None,
    severidad_editada: Severidad | None = None,
    acciones_editadas: list[str] | None = None,
) -> Path | None:
    """Registra la decisión humana en SQLite y escribe ``salidas/INC-xxx.json`` si aplica."""
    existente = _ultimo_dictamen_con_id(con, incidente_id)
    estado_nuevo = Estado(decision)
    comentario_limpio = redactar(comentario.strip())[0]

    if existente is None:
        if decision == "Rechazado":
            db.cambiar_estado(
                con, incidente_id, estado_nuevo, actor=revisor, nota=comentario_limpio
            )
            return None
        inc = db.obtener_incidente(con, incidente_id)
        ult_ej = _ultima_ejecucion(con, incidente_id)
        if ult_ej is None:
            raise ValueError("El incidente no tiene ejecución previa para guardar dictamen")
        acciones = [a.strip() for a in (acciones_editadas or []) if a.strip()] or [
            "Revisar el incidente manualmente"
        ]
        dictamen = Dictamen(
            incidente=incidente_id,
            app=inc.app_reportada,
            severidad=severidad_editada or inc.severidad_reportada,
            causa=(causa_editada or "").strip() or "Diagnóstico ingresado por revisor humano",
            linea_log=None,
            acciones=acciones[:6],
            accion_bloqueada=False,
            confianza=1.0,
        )
        revision = ResultadoRevision(requiere_humano=True, motivo="json_invalido")
        dictamen_id = db.guardar_dictamen(con, int(ult_ej["id"]), dictamen, revision)
    else:
        dictamen_id, dictamen, revision = existente
        if decision == "Corregido":
            acciones = [a.strip() for a in (acciones_editadas or dictamen.acciones) if a.strip()]
            if not acciones:
                acciones = dictamen.acciones
            dictamen = Dictamen(
                incidente=dictamen.incidente,
                app=dictamen.app,
                severidad=severidad_editada or dictamen.severidad,
                causa=(causa_editada or "").strip() or dictamen.causa,
                linea_log=dictamen.linea_log,
                acciones=acciones[:6],
                accion_bloqueada=dictamen.accion_bloqueada,
                confianza=dictamen.confianza,
            )

    db.registrar_revision(con, dictamen_id, revisor, decision, comentario_limpio)
    db.cambiar_estado(con, incidente_id, estado_nuevo, actor=revisor, nota=comentario_limpio)
    if decision in {"Aprobado", "Corregido"}:
        return _escribir_dictamen_salida(
            incidente_id, dictamen, revision, decision, revisor, comentario_limpio
        )
    return None


def _logs_disponibles() -> list[str]:
    base = Path("datos/logs")
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.glob("INC-*.log") if p.is_file())


def _siguiente_folio(con: sqlite3.Connection) -> str:
    filas = con.execute("SELECT id FROM incidentes WHERE id LIKE 'INC-%'").fetchall()
    mayor = 114
    for f in filas:
        parte = str(f["id"]).removeprefix("INC-")
        if parte.isdigit():
            mayor = max(mayor, int(parte))
    return f"INC-{mayor + 1}"


def _agregar_incidente(
    con: sqlite3.Connection,
    app_reportada: str,
    titulo: str,
    descripcion: str,
    severidad: Severidad,
    ruta_log: str,
) -> str:
    """Inserta un nuevo incidente sintético en estado ``Nuevo`` (RF-14)."""
    if not _RE_ARCHIVO_LOG.fullmatch(ruta_log):
        raise ValueError("Nombre de archivo de log inválido")
    folio = _siguiente_folio(con)
    ahora = datetime.now(UTC).isoformat()
    titulo_limpio = redactar(titulo.strip())[0]
    desc_limpia = redactar(descripcion.strip())[0]
    with con:
        con.execute(
            "INSERT INTO incidentes (id, app_reportada, titulo, descripcion, ruta_log, "
            "severidad_reportada, estado, creado_en, actualizado_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                folio,
                app_reportada.strip(),
                titulo_limpio,
                desc_limpia,
                ruta_log,
                severidad,
                Estado.NUEVO.value,
                ahora,
                ahora,
            ),
        )
    try:
        auditoria.registrar(
            "incidente_creado",
            incidente_id=folio,
            app=app_reportada.strip(),
            severidad=severidad,
        )
    except Exception:
        pass
    return folio


# --------------------------------------------------------------------------- trabajador en hilo


class ControladorModos:
    """Coordina un único hilo de trabajo compartido entre reruns y pestañas."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.hilo: threading.Thread | None = None
        self.detener = threading.Event()
        self.modo_activo: Modo | None = None
        self.intervalo_activo: bool = False
        self.pausando: bool = False
        self.inicio_lote: float = 0.0
        self.mensaje: str = ""
        self.ultimo_error: str | None = None
        self.ultimos_procesados: list[str] = []

    def esta_corriendo(self) -> bool:
        with self.lock:
            return self.hilo is not None and self.hilo.is_alive()

    def toca_lote(self, intervalo_s: int) -> bool:
        """Indica si ya pasaron `intervalo_s` desde que empezó el lote anterior (RF-07)."""
        with self.lock:
            return time.monotonic() - self.inicio_lote >= intervalo_s

    def estado_vista(self) -> dict[str, Any]:
        with self.lock:
            corriendo = self.hilo is not None and self.hilo.is_alive()
            return {
                "corriendo": corriendo,
                "modo_activo": self.modo_activo,
                "intervalo_activo": self.intervalo_activo,
                "pausando": self.pausando,
                "mensaje": self.mensaje,
                "ultimo_error": self.ultimo_error,
                "ultimos_procesados": list(self.ultimos_procesados),
            }

    def iniciar(
        self,
        modo: Modo,
        db_ruta: str,
        politicas: Politicas,
        cliente_fabrica: Callable[[Politicas], Any],
        *,
        mantener_intervalo: bool | None = None,
    ) -> bool:
        """Arranca un modo en segundo plano si no hay otro lote activo."""
        with self.lock:
            if self.hilo is not None and self.hilo.is_alive():
                return False
            self.detener = threading.Event()
            detener_actual = self.detener
            self.modo_activo = modo
            self.inicio_lote = time.monotonic()
            self.pausando = False
            self.ultimo_error = None
            if mantener_intervalo is not None:
                self.intervalo_activo = mantener_intervalo
            else:
                self.intervalo_activo = modo == "intervalos"
            self.mensaje = f"Ejecutando en modo {_MODOS_ETIQUETA[modo].lower()}..."
            hilo = threading.Thread(
                target=self._ejecutar,
                args=(modo, db_ruta, politicas, detener_actual, cliente_fabrica),
                daemon=True,
                name=f"gestor-modo-{modo}",
            )
            self.hilo = hilo
            hilo.start()
            return True

    def _ejecutar(
        self,
        modo: Modo,
        db_ruta: str,
        politicas: Politicas,
        detener: threading.Event,
        cliente_fabrica: Callable[[Politicas], Any],
    ) -> None:
        con = db.conectar(db_ruta)
        try:
            cliente = cliente_fabrica(politicas)
            if modo == "pasos":
                uno = modos.un_paso(con, cliente, politicas)
                procesados = [uno] if uno else []
            elif modo == "intervalos":
                procesados = modos.un_intervalo(con, cliente, politicas)
            else:
                procesados = modos.piloto(con, cliente, politicas, detener)
            with self.lock:
                self.ultimos_procesados = procesados
                if modo == "piloto" or not procesados:
                    self.intervalo_activo = False
                if self.pausando or detener.is_set():
                    trabajo = "lote" if modo == "intervalos" else "incidente"
                    self.mensaje = f"Ejecución pausada tras concluir el {trabajo} en curso."
                elif procesados:
                    self.mensaje = f"Completado ({modo}): {', '.join(procesados)}"
                else:
                    self.mensaje = "No hay incidentes en estado Nuevo."
        except Exception as exc:
            with self.lock:
                self.ultimo_error = f"{type(exc).__name__}: {exc}"
                self.intervalo_activo = False
                self.mensaje = f"Error en modo {modo}: {self.ultimo_error}"
        finally:
            con.close()
            with self.lock:
                self.pausando = False

    def pausar(self) -> None:
        """Señala pausa entre incidentes; el incidente en curso termina antes."""
        with self.lock:
            self.detener.set()
            self.intervalo_activo = False
            corriendo = self.hilo is not None and self.hilo.is_alive()
            if corriendo:
                self.pausando = True
                trabajo = "lote" if self.modo_activo == "intervalos" else "incidente"
                self.mensaje = f"Pausando: terminará el {trabajo} en curso..."
            else:
                self.pausando = False
                self.mensaje = "Ejecución pausada."


@st.cache_resource
def obtener_controlador() -> ControladorModos:
    """Mantiene una sola instancia del controlador entre reruns y pestañas."""
    return ControladorModos()


# --------------------------------------------------------------------------- renderizado


def _render_sidebar(
    con: sqlite3.Connection, politicas: Politicas, estado_ctrl: dict[str, Any]
) -> None:
    cfg = cargar_config()
    perfil = metricas.perfil_maquina()
    resumen = metricas.resumen_latencias(con)
    ultima = _ultima_ejecucion(con)

    with st.sidebar:
        modelos = sorted(MODELOS_CONOCIDOS)
        indice_modelo = (
            modelos.index(politicas.modelo_activo) if politicas.modelo_activo in modelos else 0
        )
        modelo_sel = st.selectbox(
            "Modelo activo",
            options=modelos,
            index=indice_modelo,
            key="ctrl_modelo",
            disabled=estado_ctrl["corriendo"],
            help="Cambia el modelo configurado en politicas/ajustable.yaml.",
        )
        if modelo_sel != politicas.modelo_activo:
            guardar_ajustable({"modelo_activo": modelo_sel})
            st.rerun()

        st.markdown(
            f"""
            <div class="gestor-box">
              <h4>¿Dónde corre el modelo?</h4>
              <div class="gestor-kv">
                <span>Motor</span><b>OpenVINO Model Server 2026.5.0 (Docker)</b>
                <span>Modelo</span><b class="mono">{_esc(politicas.modelo_activo)}</b>
                <span>Precisión</span><b>INT4</b>
                <span>Dispositivo</span><b>CPU</b>
                <span>Endpoint</span><b class="ok mono">{_esc(cfg["OVMS_URL"].removeprefix("http://"))}</b>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cpu_nombre = perfil.get("cpu", "Intel(R) Core(TM) i9-9880H CPU @ 2.30GHz")
        st.markdown(
            f"""
            <div class="gestor-box">
              <h4>Lo que ve OpenVINO</h4>
              <div class="gestor-kv">
                <span>CPU</span><b>{_esc(cpu_nombre)}</b>
                <span>Dispositivos</span><b class="mono">['CPU']</b>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        maquina = perfil.get("maquina", "MacBookPro16,1")
        nf = perfil.get("nucleos_fisicos", 8)
        nl = perfil.get("nucleos_logicos", 16)
        ram_gb = round(perfil["ram_bytes"] / (1024**3)) if perfil.get("ram_bytes") else 32
        gpus = perfil.get("gpu") or []
        gpu_txt = ", ".join(g.get("modelo", "") for g in gpus if isinstance(g, dict)) or "Sin GPU"
        docker_ram = (
            f"{perfil['docker']['ram_bytes'] / (1024**3):.1f} GB"
            if isinstance(perfil.get("docker"), dict) and perfil["docker"].get("ram_bytes")
            else "8 GB"
        )
        st.markdown(
            f"""
            <div class="gestor-box">
              <h4>La máquina</h4>
              <div class="gestor-kv">
                <span>Equipo</span><b>{_esc(maquina)}</b>
                <span>Núcleos</span><b>{_esc(nf)} núcleos, {_esc(nl)} hilos</b>
                <span>RAM</span><b>{_esc(ram_gb)} GB</b>
                <span>GPU</span><b>{_esc(gpu_txt)}</b>
                <span>NPU</span><b>No disponible</b>
                <span>Docker</span><b>{_esc(docker_ram)} asignados</b>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        _fragmento_maquina()

        if ultima is not None:
            lat_s = (
                f"{ultima['latencia_ms'] / 1000:.1f} s"
                if ultima["latencia_ms"] is not None
                else "—"
            )
            ttft_s = f"{ultima['ttft_ms'] / 1000:.1f} s" if ultima["ttft_ms"] is not None else "—"
            vel = (
                f"{ultima['tokens_por_s']:.1f} tokens/s"
                if ultima["tokens_por_s"] is not None
                else "—"
            )
            p50 = f"{resumen['p50'] / 1000:.1f} s" if resumen["p50"] is not None else "—"
            p95 = f"{resumen['p95'] / 1000:.1f} s" if resumen["p95"] is not None else "—"
            contenido_ult = (
                f"<span>Folio</span><b class='mono'>{_esc(ultima['incidente_id'])}</b>"
                f"<span>Tiempo total</span><b class='mono'>{lat_s}</b>"
                f"<span>Tokens generados</span><b class='mono'>{ultima['tokens_generados']}</b>"
                f"<span>Primer token (TTFT)</span><b class='mono'>{ttft_s}</b>"
                f"<span>Velocidad</span><b class='mono'>{vel}</b>"
                f"<span>p50 / p95 (últ. 50)</span><b class='mono'>{p50} / {p95}</b>"
            )
        else:
            contenido_ult = "<span>Sin respuestas todavía</span><b>—</b>"

        st.markdown(
            f"""
            <div class="gestor-box">
              <h4>Última respuesta</h4>
              <div class="gestor-kv">{contenido_ult}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


@st.fragment(run_every=3)
def _fragmento_maquina() -> None:
    inst = metricas.instantanea()
    cpu_pct = float(inst.get("cpu_pct") or 0.0)
    ram_usada = float(inst.get("ram_usada_gb") or 0.0)
    ram_total = float(inst.get("ram_total_gb") or 32.0)
    ram_pct = min(100.0, (100.0 * ram_usada / ram_total) if ram_total > 0 else 0.0)
    ovms = inst.get("ovms")
    if isinstance(ovms, dict):
        ovms_txt = f"{ovms['ram_mb'] / 1024:.2f} GB ({ovms['cpu_pct']:.1f}% CPU)"
    else:
        ovms_txt = "Sin lectura"
    hot_cls = " hot" if cpu_pct > 70 else ""

    st.markdown(
        f"""
        <div class="gestor-box live">
          <h4>Ahora mismo</h4>
          <div class="gestor-row2"><span>CPU</span><b>{cpu_pct:.0f} %</b></div>
          <div class="gestor-bar{hot_cls}"><i style="width:{min(100.0, cpu_pct):.1f}%"></i></div>
          <div class="gestor-row2">
            <span>RAM del sistema</span><b>{ram_usada:.1f} / {ram_total:.0f} GB</b>
          </div>
          <div class="gestor-bar"><i style="width:{ram_pct:.1f}%"></i></div>
          <div class="gestor-kv">
            <span>Contenedor OVMS</span><b class="mono">{_esc(ovms_txt)}</b>
            <span>GPU</span><b>{_esc(inst.get("gpu", "no usada"))}</b>
            <span>NPU</span><b>{_esc(inst.get("npu", "no disponible"))}</b>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_encabezado(tema: str) -> None:
    col_titulo, col_tema = st.columns([10, 2], vertical_alignment="top")
    with col_titulo:
        st.markdown(
            """
            <div class="gestor-header">
              <svg class="gestor-orbit" viewBox="0 0 760 260" aria-hidden="true">
                <ellipse cx="420" cy="150" rx="330" ry="78" fill="none"
                  stroke="currentColor" stroke-opacity=".35" stroke-width="1"
                  transform="rotate(-8 420 150)"/>
                <ellipse cx="420" cy="150" rx="230" ry="50" fill="none"
                  stroke="currentColor" stroke-opacity=".18" stroke-width="1"
                  stroke-dasharray="3 6" transform="rotate(-8 420 150)"/>
                <circle cx="742" cy="100" r="4" fill="currentColor"/>
                <circle cx="420" cy="150" r="22" fill="var(--hov)"
                  stroke="currentColor" stroke-opacity=".5"/>
                <circle cx="412" cy="143" r="6" fill="currentColor" fill-opacity=".25"/>
              </svg>
              <h1 class="gestor-title">Gestor IA de Incidentes</h1>
              <p class="gestor-sub">
                Triage de incidentes con un agente local. Datos y métricas sintéticos de
                ejemplo: ninguna app ni persona es real.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_tema:
        c_noche, c_dia = st.columns(2)
        with c_noche:
            if st.button(
                "☾",
                key="btn_tema_noche",
                help="Vista de noche",
                type="primary" if tema == "noche" else "secondary",
                use_container_width=True,
            ):
                guardar_preferencias("noche")
                st.session_state["tema"] = "noche"
                st.rerun()
        with c_dia:
            if st.button(
                "☀",
                key="btn_tema_dia",
                help="Vista de día",
                type="primary" if tema == "dia" else "secondary",
                use_container_width=True,
            ):
                guardar_preferencias("dia")
                st.session_state["tema"] = "dia"
                st.rerun()


def _render_controles(
    con: sqlite3.Connection,
    politicas: Politicas,
    ctrl: ControladorModos,
    estado_ctrl: dict[str, Any],
    cliente_fabrica: Callable[[Politicas], Any],
) -> None:
    corriendo = estado_ctrl["corriendo"] or estado_ctrl["intervalo_activo"]
    hay_nuevos = db.siguiente_nuevo(con) is not None

    c1, c2, c3, c4, c5, c6, c7 = st.columns(
        [1.4, 0.9, 1.1, 1.5, 1.1, 0.9, 1.3], vertical_alignment="bottom"
    )

    modos_lista: list[Modo] = ["pasos", "intervalos", "piloto"]
    with c1:
        modo_sel = st.selectbox(
            "Modo del agente",
            options=modos_lista,
            index=modos_lista.index(politicas.modo),
            format_func=lambda m: _MODOS_ETIQUETA[m],
            key="ctrl_modo",
            disabled=corriendo,
        )
        if modo_sel != politicas.modo:
            politicas = guardar_ajustable({"modo": modo_sel})
            st.rerun()

    with c2:
        cada_n = st.number_input(
            "Cada (s)",
            min_value=2,
            max_value=60,
            value=int(politicas.intervalo_s),
            step=1,
            key="ctrl_cada_n",
            disabled=politicas.modo != "intervalos" or corriendo,
        )
        if int(cada_n) != politicas.intervalo_s:
            politicas = guardar_ajustable({"intervalo_s": int(cada_n)})
            st.rerun()

    with c3:
        lote_k = st.number_input(
            "Incidentes por intervalo",
            min_value=1,
            max_value=5,
            value=int(politicas.lote),
            step=1,
            key="ctrl_lote_k",
            disabled=politicas.modo != "intervalos" or corriendo,
        )
        if int(lote_k) != politicas.lote:
            politicas = guardar_ajustable({"lote": int(lote_k)})
            st.rerun()

    with c4:
        umbral = st.slider(
            f"Umbral de confianza: {politicas.umbral_confianza:.2f}",
            min_value=0.50,
            max_value=0.95,
            value=float(politicas.umbral_confianza),
            step=0.05,
            key="ctrl_umbral",
        )
        if round(float(umbral), 2) != round(politicas.umbral_confianza, 2):
            politicas = guardar_ajustable({"umbral_confianza": round(float(umbral), 2)})
            st.rerun()

    with c5:
        etiqueta_go = (
            "Siguiente" if politicas.modo == "pasos" else ("En marcha" if corriendo else "Iniciar")
        )
        if st.button(
            etiqueta_go,
            key="btn_go",
            type="primary",
            disabled=corriendo or not hay_nuevos,
            use_container_width=True,
        ):
            ctrl.iniciar(
                politicas.modo,
                cargar_config()["DB_RUTA"],
                politicas,
                cliente_fabrica,
            )
            st.rerun()

    with c6:
        if st.button(
            "Pausa",
            key="btn_pausa",
            disabled=not corriendo,
            use_container_width=True,
        ):
            ctrl.pausar()
            st.rerun()

    with c7:
        if st.button(
            "Agregar incidente",
            key="btn_agregar_toggle",
            use_container_width=True,
        ):
            st.session_state["mostrar_form_nuevo"] = not st.session_state.get(
                "mostrar_form_nuevo", False
            )
            st.rerun()

    if estado_ctrl["mensaje"]:
        if estado_ctrl["ultimo_error"]:
            st.error(_plano(estado_ctrl["mensaje"]))
        elif estado_ctrl["pausando"]:
            st.warning(estado_ctrl["mensaje"])
        elif estado_ctrl["corriendo"] or estado_ctrl["intervalo_activo"]:
            st.info(estado_ctrl["mensaje"])
        else:
            st.caption(estado_ctrl["mensaje"])

    if st.session_state.get("mostrar_form_nuevo"):
        _render_formulario_nuevo_incidente(con)


def _render_formulario_nuevo_incidente(con: sqlite3.Connection) -> None:
    apps = [f["nombre"] for f in con.execute("SELECT nombre FROM apps ORDER BY nombre").fetchall()]
    logs = _logs_disponibles()
    with st.form("form_nuevo_incidente", clear_on_submit=True):
        st.subheader("Nuevo incidente sintético")
        f1, f2, f3 = st.columns([1.4, 1.0, 1.0])
        with f1:
            app_rep = st.selectbox("Aplicación afectada", options=apps or ["Portal RH"])
        with f2:
            sev = st.selectbox("Severidad reportada", options=["Baja", "Media", "Alta"], index=1)
        with f3:
            log_sel = st.selectbox("Log sintético asociado", options=logs or ["INC-101.log"])
        titulo = st.text_input(
            "Título", placeholder="Ej. Error 503 intermitente en inicio de sesión"
        )
        descripcion = st.text_area(
            "Descripción",
            placeholder="Describe los síntomas reportados (solo datos sintéticos).",
        )
        b_ok, b_cancel = st.columns([1, 1])
        enviado = b_ok.form_submit_button(
            "Crear incidente", type="primary", use_container_width=True
        )
        cancelado = b_cancel.form_submit_button("Cancelar", use_container_width=True)
        if cancelado:
            st.session_state["mostrar_form_nuevo"] = False
            st.rerun()
        if enviado:
            if not titulo.strip() or not descripcion.strip():
                st.warning("Completa título y descripción para agregar el incidente.")
            else:
                folio = _agregar_incidente(con, app_rep, titulo, descripcion, sev, log_sel)
                st.session_state["incidente_sel"] = folio
                st.session_state["mostrar_form_nuevo"] = False
                st.success(f"Incidente {folio} agregado a la cola en estado Nuevo.")
                st.rerun()


def _render_kpis(con: sqlite3.Connection) -> None:
    datos_kpi = db.kpis(con)
    por_estado = datos_kpi["por_estado"]
    total = max(1, datos_kpi["total"])
    resumen = metricas.resumen_latencias(con)

    en_cola = por_estado[Estado.NUEVO.value] + por_estado[Estado.EN_ANALISIS.value]
    diagnosticados = por_estado[Estado.DIAGNOSTICADO.value]
    req_humano = por_estado[Estado.REQUIERE_HUMANO.value]
    atendidos = (
        por_estado[Estado.APROBADO.value]
        + por_estado[Estado.CORREGIDO.value]
        + por_estado[Estado.ATENDIDO.value]
    )
    rechazados = por_estado[Estado.RECHAZADO.value]
    lat_p50 = f"{resumen['p50'] / 1000:.1f} s" if resumen["p50"] is not None else "—"

    procesados = (
        diagnosticados + req_humano + atendidos + rechazados + por_estado[Estado.ERROR.value]
    )
    escalados_pct = f"{round(100 * req_humano / procesados)} %" if procesados > 0 else "0 %"

    tarjetas = [
        ("En cola", str(en_cola), False),
        ("En análisis", str(por_estado[Estado.EN_ANALISIS.value]), False),
        ("Diagnosticados", str(diagnosticados), False),
        ("Requieren humano", str(req_humano), req_humano > 0),
        ("Atendidos", str(atendidos), False),
        ("Rechazados", str(rechazados), False),
        ("Latencia p50", lat_p50, False),
        ("Escalados", escalados_pct, False),
    ]
    tarjetas_html = "".join(
        f'<div class="kpi gestor-kpi{" alert" if alerta else ""}">'
        f"<b>{_esc(val)}</b><span>{_esc(lbl)}</span></div>"
        for lbl, val, alerta in tarjetas
    )

    barras = []
    leyendas = []
    for estado in Estado:
        n = por_estado[estado.value]
        if not n:
            continue
        color = _COLORES_MEDIDOR[estado.value]
        borde = (
            "outline:1px dashed var(--mut);outline-offset:-1px;"
            if estado == Estado.RECHAZADO
            else ""
        )
        barras.append(
            f'<i title="{_esc(estado.value)}: {n}" '
            f'style="width:{100 * n / total:.2f}%;background:{color};{borde}"></i>'
        )
        leyendas.append(f'<span><i style="background:{color}"></i>{_esc(estado.value)} {n}</span>')

    st.markdown(
        f'<div class="gestor-kpis">{tarjetas_html}</div>'
        f'<div class="gestor-meter">{"".join(barras)}</div>'
        f'<div class="gestor-legend">{"".join(leyendas)}</div>',
        unsafe_allow_html=True,
    )


def _chip_html(estado: Estado) -> str:
    cls = _CHIPS_CLASE.get(estado.value, "")
    return f'<span class="gestor-chip {cls}">{_esc(estado.value)}</span>'


@st.dialog("Log del incidente", width="large")
def _dialogo_log(con: sqlite3.Connection, incidente: Incidente, app_nombre: str) -> None:
    st.markdown(f"**{_esc(incidente.id)} · {_plano(app_nombre)}**")
    st.markdown("**Log original (datos sensibles redactados)**")
    st.code(_log_redactado(con, incidente.id), language="text")

    pasos = db.pasos_de(con, incidente.id)
    st.markdown("**Pasos del agente**")
    if pasos:
        for p in pasos:
            marca = "" if p.permitido else " · BLOQUEADA"
            st.markdown(f"**{p.n}. {_plano(p.herramienta)}** ({p.duracion_ms} ms{marca})")
            st.code(json.dumps(p.argumentos, ensure_ascii=False), language="json")
    else:
        st.caption("El agente todavía no ejecuta herramientas sobre este incidente.")

    eventos = [ev for ev in auditoria.leer(limite=400) if ev.get("incidente_id") == incidente.id]
    st.markdown("**Eventos en audit.jsonl**")
    if eventos:
        texto_ev = "\n".join(json.dumps(ev, ensure_ascii=False) for ev in eventos)
        st.code(texto_ev, language="json")
    else:
        st.caption("Sin eventos de auditoría para este incidente todavía.")


def _render_tabla_y_detalle(con: sqlite3.Connection, politicas: Politicas) -> None:
    incidentes = db.listar_incidentes(con)
    dictamenes = _todos_dictamenes_resumen(con)

    col_tabla, col_det = st.columns([1.45, 1.0], gap="medium")

    with col_tabla:
        st.subheader("Incidentes")
        f1, f2 = st.columns([1.2, 1.5])
        with f1:
            filtro_estado = st.selectbox(
                "Filtrar por estado",
                options=list(_ESTADOS_FILTRO),
                key="filtro_estado",
            )
        with f2:
            busqueda = (
                st.text_input(
                    "Buscar incidente",
                    placeholder="Folio, app o título...",
                    key="busqueda_incidente",
                )
                .strip()
                .casefold()
            )

        filtrados = [
            inc
            for inc in incidentes
            if (filtro_estado == "Todos" or inc.estado.value == filtro_estado)
            and (
                not busqueda
                or busqueda in inc.id.casefold()
                or busqueda in inc.app_reportada.casefold()
                or busqueda in inc.titulo.casefold()
            )
        ]

        if not st.session_state.get("incidente_sel") and incidentes:
            st.session_state["incidente_sel"] = incidentes[0].id

        sel_actual = st.session_state.get("incidente_sel")

        if not filtrados:
            st.info("No hay incidentes que coincidan con el filtro.")
        else:
            contenedor = st.container(height=540)
            with contenedor:
                for inc in filtrados:
                    par = dictamenes.get(inc.id)
                    app_obj = db.obtener_app(con, inc.app_reportada)
                    app_nombre = app_obj.nombre if app_obj else inc.app_reportada
                    if par is not None:
                        d_item, _ = par
                        resumen_txt = redactar(d_item.causa)[0]
                        conf_txt = f"{d_item.confianza:.2f}"
                        app_nombre = d_item.app or app_nombre
                    else:
                        resumen_txt = redactar(inc.titulo)[0]
                        conf_txt = "—"

                    es_sel = inc.id == sel_actual
                    rc1, rc2, rc3, rc4 = st.columns(
                        [1.2, 1.5, 2.5, 1.1], vertical_alignment="center"
                    )
                    with rc1:
                        if st.button(
                            inc.id,
                            key=f"sel_{inc.id}",
                            type="primary" if es_sel else "secondary",
                            use_container_width=True,
                        ):
                            st.session_state["incidente_sel"] = inc.id
                            st.rerun()
                    with rc2:
                        st.markdown(
                            f"<div><strong>{_esc(app_nombre)}</strong><br>"
                            f"<span class='sev-{_esc(inc.severidad_reportada)}'>"
                            f"{_esc(inc.severidad_reportada)}</span> · "
                            f"{_chip_html(inc.estado)}</div>",
                            unsafe_allow_html=True,
                        )
                    with rc3:
                        st.markdown(
                            f"<div class='{'gestor-row-sel' if es_sel else ''}'>"
                            f"{_esc(resumen_txt)}<br>"
                            f"<span class='gestor-note'>Confianza: {_esc(conf_txt)}</span></div>",
                            unsafe_allow_html=True,
                        )
                    with rc4:
                        if st.button(
                            "Ver log",
                            key=f"row_log_{inc.id}",
                            use_container_width=True,
                        ):
                            st.session_state["incidente_sel"] = inc.id
                            st.session_state["abrir_modal_log"] = inc.id
                            st.rerun()

    with col_det:
        st.subheader("Detalle del incidente")
        sel_id = st.session_state.get("incidente_sel")
        if not sel_id:
            st.info("Elige un incidente para ver su detalle.")
            return
        try:
            inc = db.obtener_incidente(con, sel_id)
        except KeyError:
            st.info("Elige un incidente para ver su detalle.")
            return

        app_obj = db.obtener_app(con, inc.app_reportada)
        app_nombre = app_obj.nombre if app_obj else inc.app_reportada
        st.markdown(
            f"{_chip_html(inc.estado)}<h3 style='margin:6px 0 4px'>{_esc(inc.titulo)}</h3>"
            f"<p class='gestor-note'><span class='gestor-mono'>{_esc(inc.id)}</span> · "
            f"{_esc(app_nombre)} · severidad "
            f"<span class='sev-{_esc(inc.severidad_reportada)}'>"
            f"{_esc(inc.severidad_reportada)}</span></p>",
            unsafe_allow_html=True,
        )
        st.markdown(_plano(inc.descripcion))
        st.caption("Log del incidente (datos sensibles redactados)")
        with st.container(height=240):
            st.code(_log_redactado(con, inc.id), language="text")

        pasos = db.pasos_de(con, inc.id)
        if inc.estado == Estado.NUEVO and not pasos:
            st.info("El agente aún no revisa este incidente.")
        else:
            st.markdown("**Herramientas que usó el agente, en orden**")
            if pasos:
                for p in pasos:
                    st.markdown(
                        f"- {_plano(p.herramienta)} — {p.duracion_ms} ms"
                        + ("" if p.permitido else " (rechazada)")
                    )
            else:
                st.caption("Sin herramientas registradas todavía.")

            par = db.ultimo_dictamen(con, inc.id)
            if par is not None:
                d_det, rev_det = par
                baja_conf = d_det.confianza < politicas.umbral_confianza
                pct = max(0, min(100, round(d_det.confianza * 100)))
                st.markdown("**Diagnóstico**")
                st.markdown(_plano(d_det.causa))
                if d_det.linea_log is not None:
                    st.caption(f"Evidencia citada: línea {d_det.linea_log} del log")
                st.markdown(
                    f'<div style="margin:6px 0">'
                    f'<span class="gestor-conf-bar{" low" if baja_conf else ""}">'
                    f'<i style="width:{pct}%"></i></span>'
                    f"<span>confianza {d_det.confianza:.2f}</span></div>",
                    unsafe_allow_html=True,
                )
                st.markdown("**Acción propuesta**")
                for idx, accion in enumerate(d_det.acciones, start=1):
                    st.markdown(f"{idx}. {_plano(accion)}")

                ej = _ultima_ejecucion(con, inc.id)
                if ej and ej.get("latencia_ms") is not None:
                    vel_txt = f"{ej['tokens_por_s']:.1f}" if ej["tokens_por_s"] is not None else "—"
                    st.caption(
                        f"{ej['latencia_ms'] / 1000:.1f} s · {ej['tokens_generados']} tokens · "
                        f"{vel_txt} tokens/s · CPU"
                    )

                if rev_det.requiere_humano:
                    motivo_txt = _MOTIVOS_TEXTO.get(
                        rev_det.motivo or "", rev_det.motivo or "revisión"
                    )
                    st.markdown(
                        f'<div class="gestor-why"><b>Pasa a revisión humana:</b> '
                        f"{_esc(motivo_txt)}.</div>",
                        unsafe_allow_html=True,
                    )

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Ver log del incidente", key="btn_det_log", use_container_width=True):
                st.session_state["abrir_modal_log"] = inc.id
                st.rerun()
        with b2:
            revisor = cargar_config()["REVISOR"]
            if inc.estado in {Estado.APROBADO, Estado.CORREGIDO}:
                if st.button("Marcar atendido", key="btn_atender", use_container_width=True):
                    db.cambiar_estado(con, inc.id, Estado.ATENDIDO, actor=revisor)
                    st.rerun()
            elif inc.estado == Estado.ERROR:
                if st.button("Reintentar", key="btn_reintentar", use_container_width=True):
                    db.cambiar_estado(con, inc.id, Estado.NUEVO, actor=revisor, nota="reintento")
                    st.rerun()


def _render_bandeja(con: sqlite3.Connection) -> None:
    st.subheader("Bandeja de intervención humana")
    st.caption(
        "El agente solo diagnostica y propone. Cerrar un incidente siempre lo decide una persona."
    )

    pendientes = db.listar_incidentes(con, Estado.REQUIERE_HUMANO) + db.listar_incidentes(
        con, Estado.DIAGNOSTICADO
    )
    if not pendientes:
        st.info("No hay casos esperando a una persona.")
        return

    revisor = cargar_config()["REVISOR"]
    editando_id = st.session_state.get("editando_incidente")

    cols = st.columns(2, gap="medium")
    for idx, inc in enumerate(pendientes):
        par = db.ultimo_dictamen(con, inc.id)
        app_obj = db.obtener_app(con, inc.app_reportada)
        app_nombre = app_obj.nombre if app_obj else inc.app_reportada
        es_urg = inc.estado == Estado.REQUIERE_HUMANO

        with cols[idx % 2]:
            etiqueta = "Requiere intervención" if es_urg else "Listo para confirmar"
            if par is not None:
                d_item, rev_item = par
                causa_txt = redactar(d_item.causa)[0]
                propuesta_txt = "; ".join(redactar(a)[0] for a in d_item.acciones)
                motivo_txt = (
                    _MOTIVOS_TEXTO.get(rev_item.motivo or "", rev_item.motivo or "revisión")
                    if rev_item.requiere_humano
                    else f"Confianza {d_item.confianza:.2f}, sin reglas de escalamiento"
                )
            else:
                causa_txt = "El agente no entregó un dictamen JSON válido."
                propuesta_txt = "Capturar diagnóstico corregido o rechazar para soporte."
                motivo_txt = _MOTIVOS_TEXTO["json_invalido"]

            st.markdown(
                f'<div class="gestor-card{" urg" if es_urg else ""}">'
                f"{_chip_html(inc.estado)} "
                f'<span class="gestor-mono">{_esc(inc.id)}</span> · {_esc(app_nombre)} '
                f'<span class="gestor-note">({etiqueta})</span>'
                f"<p style='margin:8px 0 4px'><strong>{_esc(causa_txt)}</strong></p>"
                f"<p style='margin:0 0 4px'>Propuesta: {_esc(propuesta_txt)}</p>"
                f"<p class='gestor-note' style='margin:0'>Motivo: {_esc(motivo_txt)}.</p>"
                f"</div>",
                unsafe_allow_html=True,
            )

            if editando_id == inc.id:
                causa_def = par[0].causa if par is not None else ""
                sev_def = par[0].severidad if par is not None else inc.severidad_reportada
                acciones_def = "\n".join(par[0].acciones) if par is not None else ""
                nueva_causa = st.text_area(
                    "Diagnóstico corregido",
                    value=causa_def,
                    key=f"ed_causa_{inc.id}",
                )
                sevs: list[Severidad] = ["Baja", "Media", "Alta"]
                nueva_sev = st.selectbox(
                    "Severidad",
                    options=sevs,
                    index=sevs.index(sev_def),
                    key=f"ed_sev_{inc.id}",
                )
                nuevas_acciones = st.text_area(
                    "Acciones propuestas (una por línea)",
                    value=acciones_def,
                    key=f"ed_acc_{inc.id}",
                )
                comentario_ed = st.text_input(
                    "Comentario de revisión",
                    key=f"ed_com_{inc.id}",
                )
                g1, g2 = st.columns(2)
                if g1.button(
                    "Guardar y aprobar",
                    key=f"guardar_{inc.id}",
                    type="primary",
                    use_container_width=True,
                ):
                    lista_acc = [ln.strip() for ln in nuevas_acciones.splitlines() if ln.strip()]
                    _decidir_incidente(
                        con,
                        inc.id,
                        "Corregido",
                        revisor,
                        comentario=comentario_ed,
                        causa_editada=nueva_causa,
                        severidad_editada=nueva_sev,
                        acciones_editadas=lista_acc,
                    )
                    st.session_state["editando_incidente"] = None
                    st.session_state["incidente_sel"] = inc.id
                    st.rerun()
                if g2.button("Cancelar", key=f"cancelar_{inc.id}", use_container_width=True):
                    st.session_state["editando_incidente"] = None
                    st.rerun()
            else:
                a1, a2, a3, a4 = st.columns(4)
                if a1.button(
                    "Aprobar",
                    key=f"aprobar_{inc.id}",
                    type="primary",
                    disabled=par is None,
                    use_container_width=True,
                ):
                    _decidir_incidente(con, inc.id, "Aprobado", revisor)
                    st.session_state["incidente_sel"] = inc.id
                    st.rerun()
                if a2.button("Corregir", key=f"corregir_{inc.id}", use_container_width=True):
                    st.session_state["editando_incidente"] = inc.id
                    st.rerun()
                if a3.button("Rechazar", key=f"rechazar_{inc.id}", use_container_width=True):
                    _decidir_incidente(con, inc.id, "Rechazado", revisor)
                    st.session_state["incidente_sel"] = inc.id
                    st.rerun()
                if a4.button("Ver log", key=f"inbox_log_{inc.id}", use_container_width=True):
                    st.session_state["incidente_sel"] = inc.id
                    st.session_state["abrir_modal_log"] = inc.id
                    st.rerun()


def _render_auditoria() -> None:
    st.subheader("Log de auditoría (audit.jsonl)")
    entradas = auditoria.leer(limite=60)
    if not entradas:
        st.caption("Sin registros de auditoría todavía.")
        return
    texto = "\n".join(json.dumps(e, ensure_ascii=False) for e in entradas)
    with st.container(height=260):
        st.code(texto, language="json")


@st.fragment(run_every=2)
def _fragmento_estado_trabajador(ctrl: ControladorModos) -> None:
    """Sincroniza la interfaz mientras un hilo en segundo plano procesa la cola."""
    corriendo = ctrl.esta_corriendo()
    estaba = st.session_state.get("_trabajador_estaba_corriendo", False)
    st.session_state["_trabajador_estaba_corriendo"] = corriendo
    if corriendo or estaba:
        if not corriendo and estaba:
            st.rerun()


def _montar_disparador_intervalos(
    politicas: Politicas,
    ctrl: ControladorModos,
    cliente_fabrica: Callable[[Politicas], Any],
) -> None:
    """Programa el siguiente lote en modo intervalos sin apilar llamadas."""

    @st.fragment(run_every=1)
    def _tick_intervalo() -> None:
        estado = ctrl.estado_vista()
        if not estado["intervalo_activo"] or estado["corriendo"]:
            return
        if not ctrl.toca_lote(politicas.intervalo_s):
            return
        db_ruta = cargar_config()["DB_RUTA"]
        con = db.conectar(db_ruta)
        try:
            hay_nuevo = db.siguiente_nuevo(con) is not None
        finally:
            con.close()
        if hay_nuevo:
            ctrl.iniciar(
                "intervalos",
                db_ruta,
                politicas,
                cliente_fabrica,
                mantener_intervalo=True,
            )
            st.rerun()
        else:
            with ctrl.lock:
                ctrl.intervalo_activo = False

    _tick_intervalo()


# --------------------------------------------------------------------------- entrada principal


def main(cliente_fabrica: Callable[[Politicas], Any] = _crear_cliente) -> None:
    """Construye y renderiza el tablero completo."""
    st.set_page_config(
        page_title="Gestor IA de Incidentes",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if "tema" not in st.session_state:
        st.session_state["tema"] = cargar_preferencias()["tema"]
    tema = st.session_state["tema"]
    _inyectar_estilos(tema)

    politicas = cargar_politicas()
    ctrl = obtener_controlador()
    estado_ctrl = ctrl.estado_vista()

    con = db.conectar(cargar_config()["DB_RUTA"])
    try:
        try:
            con.execute("SELECT 1 FROM incidentes LIMIT 1").fetchone()
        except sqlite3.OperationalError:
            st.error("La base de datos no tiene el esquema cargado. Ejecuta `make datos`.")
            return

        _render_sidebar(con, politicas, estado_ctrl)
        _render_encabezado(tema)
        _render_controles(con, politicas, ctrl, estado_ctrl, cliente_fabrica)
        _render_kpis(con)
        _render_tabla_y_detalle(con, politicas)
        _render_bandeja(con)
        _render_auditoria()

        modal_id = st.session_state.pop("abrir_modal_log", None)
        if modal_id:
            try:
                inc_modal = db.obtener_incidente(con, modal_id)
                app_obj = db.obtener_app(con, inc_modal.app_reportada)
                app_nom = app_obj.nombre if app_obj else inc_modal.app_reportada
                _dialogo_log(con, inc_modal, app_nom)
            except KeyError:
                pass
    finally:
        con.close()

    if estado_ctrl["corriendo"] or st.session_state.get("_trabajador_estaba_corriendo"):
        _fragmento_estado_trabajador(ctrl)
    if estado_ctrl["intervalo_activo"] and politicas.modo == "intervalos":
        _montar_disparador_intervalos(politicas, ctrl, cliente_fabrica)


if __name__ == "__main__":
    main()
