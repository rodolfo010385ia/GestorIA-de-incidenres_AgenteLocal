"""Estado del agente en SQLite (modo WAL, FTS5 para runbooks) y máquina de estados.

Reglas (ver `skills/sqlite-estado`):

- Se abre siempre con `conectar`; los parámetros van con `?`, nunca en f-strings.
- Cada cambio de estado pasa por `cambiar_estado`, en una sola transacción.
- Fechas en ISO 8601 con zona (UTC); el tablero las muestra en America/Mexico_City.
- Cada hilo o proceso abre su propia conexión (el tablero lee mientras el agente escribe).
"""

import csv
import json
import logging
import re
import sqlite3
import unicodedata
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

from app import auditoria
from app.esquemas import (
    App,
    Decision,
    Dictamen,
    Ejecucion,
    Estado,
    Incidente,
    Paso,
    ResultadoRevision,
)

_log = logging.getLogger(__name__)

RUTA_ESQUEMA = Path(__file__).with_name("esquema.sql")

# Transiciones permitidas por `cambiar_estado` (docs/ARCHITECTURE.md > Contratos).
# En análisis -> Nuevo existe, pero solo la usa `recuperar_en_analisis` (RF-17).
TRANSICIONES: dict[Estado, frozenset[Estado]] = {
    Estado.NUEVO: frozenset({Estado.EN_ANALISIS}),
    Estado.EN_ANALISIS: frozenset({Estado.DIAGNOSTICADO, Estado.REQUIERE_HUMANO, Estado.ERROR}),
    Estado.DIAGNOSTICADO: frozenset({Estado.APROBADO, Estado.CORREGIDO, Estado.RECHAZADO}),
    Estado.REQUIERE_HUMANO: frozenset({Estado.APROBADO, Estado.CORREGIDO, Estado.RECHAZADO}),
    Estado.APROBADO: frozenset({Estado.ATENDIDO}),
    Estado.CORREGIDO: frozenset({Estado.ATENDIDO}),
    Estado.RECHAZADO: frozenset(),
    Estado.ATENDIDO: frozenset(),
    Estado.ERROR: frozenset({Estado.NUEVO}),
}

# Columnas de `ejecuciones` que `cerrar_ejecucion` puede cambiar (lista cerrada).
_CAMPOS_EJECUCION = frozenset(
    {
        "modelo",
        "precision",
        "dispositivo",
        "fin",
        "estado",
        "ttft_ms",
        "tokens_por_s",
        "tokens_generados",
        "latencia_ms",
        "cpu_pct",
        "ram_mb",
        "json_valido",
    }
)

_DECISIONES = ("Aprobado", "Corregido", "Rechazado")
_PALABRAS_VACIAS = frozenset({"de", "del", "la", "el", "los", "las", "y"})
_MAX_FRAGMENTO = 1500
_MAX_TERMINOS_FTS = 20


class TransicionInvalida(Exception):
    """Transición de estado no permitida."""


# --------------------------------------------------------------------------- utilidades


def _ahora() -> str:
    return datetime.now(UTC).isoformat()


def _sql(valor):
    """Convierte un valor de Python a algo que SQLite guarda tal cual."""
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, bool):
        return int(valor)
    return valor


def _auditar(evento: str, **datos) -> None:
    """Escribe en la auditoría sin fallar: el estado ya quedó guardado (F-07 puede no existir)."""
    try:
        auditoria.registrar(evento, **datos)
    except NotImplementedError:
        pass
    except Exception:  # la auditoría nunca debe romper una transición ya confirmada
        _log.warning("No se pudo registrar el evento de auditoría %r", evento, exc_info=True)


def _normalizar(texto: str) -> str:
    """Minúsculas, sin acentos ni artículos, para comparar nombres de apps."""
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    palabras = re.findall(r"\w+", sin_acentos.casefold())
    return " ".join(p for p in palabras if p not in _PALABRAS_VACIAS)


def _a_incidente(fila: sqlite3.Row) -> Incidente:
    return Incidente.model_validate(dict(fila))


# --------------------------------------------------------------------------- conexión y esquema


def conectar(ruta: str = "estado.db") -> sqlite3.Connection:
    """Abre la base con WAL, llaves foráneas, espera de 5 s ante bloqueo y filas por nombre."""
    con = sqlite3.connect(ruta, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")  # en :memory: SQLite lo ignora sin error
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=5000")
    return con


def crear_esquema(con) -> None:
    """Crea las tablas, los índices y `runbooks_fts` si no existen (idempotente)."""
    con.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- carga de datos


def _secciones_runbook(texto: str) -> list[tuple[str, str]]:
    """Divide un runbook en (título, contenido) por cada encabezado `## `."""
    partes = re.split(r"^## ", texto, flags=re.MULTILINE)
    secciones = []
    for parte in partes[1:]:
        titulo, _, cuerpo = parte.partition("\n")
        secciones.append((titulo.strip(), cuerpo.strip()))
    return secciones


def cargar_semilla(con, carpeta_datos: str = "datos") -> dict[str, int]:
    """Carga apps, incidentes, historial y runbooks desde `datos/`. Idempotente.

    No pisa el estado de un incidente que ya existe: para empezar de cero se borra
    `estado.db` (scripts/cargar_datos.py --reiniciar). Devuelve las filas por tabla.
    """
    crear_esquema(con)
    base = Path(carpeta_datos)

    with (base / "apps.csv").open(encoding="utf-8", newline="") as f:
        apps = [App(**{**fila, "runbook": fila["runbook"] or None}) for fila in csv.DictReader(f)]
    incidentes = [
        Incidente.model_validate_json(ruta.read_text(encoding="utf-8"))
        for ruta in sorted((base / "incidentes").glob("INC-*.json"))
    ]
    with (base / "historial.csv").open(encoding="utf-8", newline="") as f:
        historial = list(csv.DictReader(f))
    nombre_por_runbook = {a.runbook: a.nombre for a in apps if a.runbook}

    with con:
        for a in apps:
            con.execute(
                "INSERT INTO apps (id, nombre, dueno, stack, criticidad, runbook) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (id) DO UPDATE SET nombre = excluded.nombre, "
                "dueno = excluded.dueno, stack = excluded.stack, "
                "criticidad = excluded.criticidad, runbook = excluded.runbook",
                (a.id, a.nombre, a.dueno, a.stack, a.criticidad, a.runbook),
            )
        for i in incidentes:
            con.execute(
                "INSERT OR IGNORE INTO incidentes (id, app_reportada, titulo, descripcion, "
                "ruta_log, severidad_reportada, estado, creado_en, actualizado_en) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    i.id,
                    i.app_reportada,
                    i.titulo,
                    i.descripcion,
                    i.ruta_log,
                    i.severidad_reportada,
                    _sql(i.estado),
                    _sql(i.creado_en),
                    _sql(i.actualizado_en),
                ),
            )
        for h in historial:
            con.execute(
                "INSERT OR IGNORE INTO historial (incidente_id, app, resumen, solucion, fecha) "
                "VALUES (?, ?, ?, ?, ?)",
                (h["incidente_id"], h["app"], h["resumen"], h["solucion"], h["fecha"]),
            )
        # FTS5 no tiene llaves únicas: se rehace completo dentro de la misma transacción.
        con.execute("DELETE FROM runbooks_fts")
        for ruta in sorted((base / "runbooks").glob("RB-*.md")):
            runbook = ruta.stem
            nombre_app = nombre_por_runbook.get(runbook, "")
            for titulo, contenido in _secciones_runbook(ruta.read_text(encoding="utf-8")):
                con.execute(
                    "INSERT INTO runbooks_fts (app, titulo, contenido) VALUES (?, ?, ?)",
                    (nombre_app, f"{runbook} · {titulo}", contenido),
                )

    return {
        tabla: con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]  # noqa: S608
        for tabla in ("apps", "incidentes", "historial", "runbooks_fts")
    }


# --------------------------------------------------------------------------- consultas


def obtener_app(con, nombre_o_id: str) -> App | None:
    """Ubica una app por id, por nombre exacto o por el nombre tal como lo escribió quien reporta.

    Ignora mayúsculas, acentos y artículos ("portal de rh" -> Portal RH). Si el texto contiene
    el nombre de una sola app ("sistema de inventario" -> Inventario), devuelve esa.
    """
    texto = nombre_o_id.strip()
    if not texto:
        return None
    filas = con.execute("SELECT * FROM apps").fetchall()
    for fila in filas:
        if fila["id"].casefold() == texto.casefold():
            return App.model_validate(dict(fila))

    buscado = _normalizar(texto)
    for fila in filas:
        if _normalizar(fila["nombre"]) == buscado:
            return App.model_validate(dict(fila))

    palabras = set(buscado.split())
    contenidas = [
        (len(nombre), fila)
        for fila in filas
        if (nombre := set(_normalizar(fila["nombre"]).split())) and nombre <= palabras
    ]
    if contenidas:
        mayor = max(n for n, _ in contenidas)
        mejores = [fila for n, fila in contenidas if n == mayor]
        if len(mejores) == 1:
            return App.model_validate(dict(mejores[0]))
    return None


def obtener_incidente(con, incidente_id: str) -> Incidente:
    """Devuelve el incidente; `KeyError` si no existe."""
    fila = con.execute("SELECT * FROM incidentes WHERE id = ?", (incidente_id,)).fetchone()
    if fila is None:
        raise KeyError(incidente_id)
    return _a_incidente(fila)


def listar_incidentes(con, estado: Estado | None = None) -> list[Incidente]:
    """Lista los incidentes por id (INC-101 primero), opcionalmente de un solo estado."""
    if estado is None:
        filas = con.execute("SELECT * FROM incidentes ORDER BY id").fetchall()
    else:
        filas = con.execute(
            "SELECT * FROM incidentes WHERE estado = ? ORDER BY id",
            (_sql(Estado(estado)),),
        ).fetchall()
    return [_a_incidente(f) for f in filas]


def siguiente_nuevo(con) -> Incidente | None:
    """El `Nuevo` de menor id (la cola va en orden de id, así el demo empieza en INC-101).

    `None` si la cola está vacía.
    """
    fila = con.execute(
        "SELECT * FROM incidentes WHERE estado = ? ORDER BY id LIMIT 1",
        (Estado.NUEVO.value,),
    ).fetchone()
    return None if fila is None else _a_incidente(fila)


# --------------------------------------------------------------------------- transiciones


def _transicionar(
    con, incidente_id: str, nuevo: Estado, actor: str, nota: str, *, recuperacion: bool = False
) -> Estado:
    """Valida y aplica una transición. Debe llamarse dentro de una transacción abierta."""
    fila = con.execute("SELECT estado FROM incidentes WHERE id = ?", (incidente_id,)).fetchone()
    if fila is None:
        raise KeyError(incidente_id)
    actual = Estado(fila["estado"])
    permitidas = TRANSICIONES[actual]
    if recuperacion:
        permitidas = permitidas | {Estado.NUEVO}
    if nuevo not in permitidas:
        raise TransicionInvalida(f"{incidente_id}: {actual.value} -> {nuevo.value} no se permite")
    # El WHERE con el estado leído evita pisar un cambio hecho por otro proceso.
    cambiadas = con.execute(
        "UPDATE incidentes SET estado = ?, actualizado_en = ? WHERE id = ? AND estado = ?",
        (nuevo.value, _ahora(), incidente_id, actual.value),
    ).rowcount
    if cambiadas == 0:
        raise TransicionInvalida(f"{incidente_id}: otro proceso cambió el estado primero")
    return actual


def cambiar_estado(con, incidente_id: str, nuevo: Estado, actor: str, nota: str = "") -> None:
    """Cambia el estado de un incidente si la transición está permitida.

    Todo ocurre en una transacción: si no se permite, lanza `TransicionInvalida` y no
    cambia nada. `KeyError` si el incidente no existe. Al confirmar, registra en la auditoría.
    """
    try:
        nuevo = Estado(nuevo)
    except ValueError as exc:
        raise TransicionInvalida(f"Estado desconocido: {nuevo!r}") from exc
    with con:
        if not con.in_transaction:
            con.execute("BEGIN IMMEDIATE")  # toma el bloqueo de escritura antes de leer
        anterior = _transicionar(con, incidente_id, nuevo, actor, nota)
    _auditar(
        "transicion",
        incidente_id=incidente_id,
        desde=anterior.value,
        hacia=nuevo.value,
        actor=actor,
        nota=nota,
    )


def recuperar_en_analisis(con) -> int:
    """RF-17: al reiniciar, los incidentes que quedaron En análisis vuelven a Nuevo.

    También cierra como `Error` las ejecuciones que quedaron abiertas. Devuelve cuántos.
    """
    with con:
        if not con.in_transaction:
            con.execute("BEGIN IMMEDIATE")
        ids = [
            f["id"]
            for f in con.execute(
                "SELECT id FROM incidentes WHERE estado = ? ORDER BY id",
                (Estado.EN_ANALISIS.value,),
            )
        ]
        for incidente_id in ids:
            _transicionar(
                con,
                incidente_id,
                Estado.NUEVO,
                "sistema",
                "recuperación al reiniciar (RF-17)",
                recuperacion=True,
            )
            con.execute(
                "UPDATE ejecuciones SET fin = ?, estado = ? WHERE incidente_id = ? AND fin IS NULL",
                (_ahora(), Estado.ERROR.value, incidente_id),
            )
    for incidente_id in ids:
        _auditar(
            "transicion",
            incidente_id=incidente_id,
            desde=Estado.EN_ANALISIS.value,
            hacia=Estado.NUEVO.value,
            actor="sistema",
            nota="recuperación al reiniciar (RF-17)",
        )
    return len(ids)


# --------------------------------------------------------------------------- ejecuciones


def abrir_ejecucion(con, ej: Ejecucion) -> int:
    """Inserta la corrida del agente y devuelve su id (ignora `ej.id`)."""
    with con:
        cursor = con.execute(
            "INSERT INTO ejecuciones (incidente_id, modo, modelo, precision, dispositivo, "
            "inicio, fin, estado, ttft_ms, tokens_por_s, tokens_generados, latencia_ms, "
            "cpu_pct, ram_mb, json_valido) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ej.incidente_id,
                ej.modo,
                ej.modelo,
                ej.precision,
                ej.dispositivo,
                _sql(ej.inicio),
                _sql(ej.fin),
                _sql(ej.estado),
                ej.ttft_ms,
                ej.tokens_por_s,
                ej.tokens_generados,
                ej.latencia_ms,
                ej.cpu_pct,
                ej.ram_mb,
                _sql(ej.json_valido),
            ),
        )
    return int(cursor.lastrowid)


def cerrar_ejecucion(con, ejecucion_id: int, **campos) -> None:
    """Actualiza las métricas de una ejecución; `fin` es la hora actual si no se indica.

    `ValueError` si algún campo no existe; `KeyError` si la ejecución no existe.
    """
    campos.setdefault("fin", _ahora())
    desconocidos = set(campos) - _CAMPOS_EJECUCION
    if desconocidos:
        raise ValueError(f"Campos de ejecución desconocidos: {sorted(desconocidos)}")
    columnas = sorted(campos)  # solo nombres de la lista cerrada, nunca texto del usuario
    asignaciones = ", ".join(f"{c} = ?" for c in columnas)
    with con:
        cambiadas = con.execute(
            f"UPDATE ejecuciones SET {asignaciones} WHERE id = ?",  # noqa: S608
            [*(_sql(campos[c]) for c in columnas), ejecucion_id],
        ).rowcount
    if cambiadas == 0:
        raise KeyError(ejecucion_id)


def registrar_paso(con, paso: Paso) -> None:
    """Guarda un paso del agente (herramienta llamada, permitida o no)."""
    with con:
        con.execute(
            "INSERT INTO pasos (ejecucion_id, n, herramienta, argumentos, resumen_resultado, "
            "permitido, duracion_ms, ts) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                paso.ejecucion_id,
                paso.n,
                paso.herramienta,
                json.dumps(paso.argumentos, ensure_ascii=False, default=str),
                paso.resumen_resultado[:500],
                int(paso.permitido),
                paso.duracion_ms,
                _sql(paso.ts),
            ),
        )


def pasos_de(con, incidente_id: str) -> list[Paso]:
    """Todos los pasos del incidente, por ejecución y número de paso."""
    filas = con.execute(
        "SELECT p.* FROM pasos p JOIN ejecuciones e ON e.id = p.ejecucion_id "
        "WHERE e.incidente_id = ? ORDER BY e.id, p.n, p.id",
        (incidente_id,),
    ).fetchall()
    return [
        Paso(
            ejecucion_id=f["ejecucion_id"],
            n=f["n"],
            herramienta=f["herramienta"],
            argumentos=json.loads(f["argumentos"]),
            resumen_resultado=f["resumen_resultado"],
            permitido=bool(f["permitido"]),
            duracion_ms=f["duracion_ms"],
            ts=f["ts"],
        )
        for f in filas
    ]


# --------------------------------------------------------------------------- dictámenes


def guardar_dictamen(con, ejecucion_id: int, d: Dictamen, r: ResultadoRevision) -> int:
    """Guarda el dictamen y el resultado de la revisión; devuelve su id.

    No cambia el estado del incidente: eso lo hace `cambiar_estado`.
    """
    with con:
        cursor = con.execute(
            "INSERT INTO dictamenes (ejecucion_id, incidente_id, severidad, app, causa, "
            "linea_log_citada, acciones, accion_bloqueada, confianza, requiere_humano, "
            "motivo, creado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ejecucion_id,
                d.incidente,
                d.severidad,
                d.app,
                d.causa,
                d.linea_log,
                json.dumps(d.acciones, ensure_ascii=False),
                int(d.accion_bloqueada),
                d.confianza,
                int(r.requiere_humano),
                r.motivo,
                _ahora(),
            ),
        )
    return int(cursor.lastrowid)


def ultimo_dictamen(con, incidente_id: str) -> tuple[Dictamen, ResultadoRevision] | None:
    """El dictamen más reciente del incidente con su revisión, o `None` si no hay."""
    f = con.execute(
        "SELECT * FROM dictamenes WHERE incidente_id = ? ORDER BY id DESC LIMIT 1",
        (incidente_id,),
    ).fetchone()
    if f is None:
        return None
    dictamen = Dictamen(
        incidente=f["incidente_id"],
        app=f["app"],
        severidad=f["severidad"],
        causa=f["causa"],
        linea_log=f["linea_log_citada"],
        acciones=json.loads(f["acciones"]),
        accion_bloqueada=bool(f["accion_bloqueada"]),
        confianza=f["confianza"],
    )
    revision = ResultadoRevision(requiere_humano=bool(f["requiere_humano"]), motivo=f["motivo"])
    return dictamen, revision


def registrar_revision(
    con, dictamen_id: int, revisor: str, decision: Decision, comentario: str = ""
) -> None:
    """Guarda la decisión de una persona sobre un dictamen.

    No cambia el estado del incidente: quien llama también usa `cambiar_estado`
    (los valores de `Decision` coinciden con los de `Estado`).
    """
    if decision not in _DECISIONES:
        raise ValueError(f"Decisión desconocida: {decision!r}")
    with con:
        con.execute(
            "INSERT INTO revisiones (dictamen_id, revisor, decision, comentario, ts) "
            "VALUES (?, ?, ?, ?, ?)",
            (dictamen_id, revisor, decision, comentario, _ahora()),
        )


# --------------------------------------------------------------------------- búsquedas


def buscar_runbooks(con, consulta: str, limite: int = 3) -> list[dict]:
    """Busca en los runbooks con FTS5 y ordena por bm25 (mejor primero).

    Cada palabra de la consulta va entre comillas dobles, así el texto del modelo no puede
    inyectar sintaxis de FTS5; cualquier palabra que coincida cuenta (OR).
    """
    terminos = list(dict.fromkeys(re.findall(r"\w+", consulta)))[:_MAX_TERMINOS_FTS]
    if not terminos or limite < 1:
        return []
    expresion = " OR ".join(f'"{t}"' for t in terminos)
    filas = con.execute(
        "SELECT app, titulo, contenido, bm25(runbooks_fts, 3.0, 2.0, 1.0) AS puntaje "
        "FROM runbooks_fts WHERE runbooks_fts MATCH ? ORDER BY puntaje LIMIT ?",
        (expresion, limite),
    ).fetchall()
    resultados = []
    for f in filas:
        runbook, _, titulo = f["titulo"].partition(" · ")
        resultados.append(
            {
                "runbook": runbook,
                "app": f["app"],
                "titulo": titulo,
                "fragmento": f["contenido"][:_MAX_FRAGMENTO],
                "puntaje": round(-f["puntaje"], 3),
            }
        )
    return resultados


def historial_app(con, app: str, limite: int = 5) -> list[dict]:
    """Incidentes pasados de una app (por nombre o id), los más recientes primero."""
    if limite < 1:
        return []
    encontrada = obtener_app(con, app)
    nombre = encontrada.nombre if encontrada else app
    filas = con.execute(
        "SELECT incidente_id, app, resumen, solucion, fecha FROM historial "
        "WHERE app = ? COLLATE NOCASE ORDER BY fecha DESC, id DESC LIMIT ?",
        (nombre, limite),
    ).fetchall()
    return [dict(f) for f in filas]


# --------------------------------------------------------------------------- KPIs


def kpis(con) -> dict:
    """Conteos para las tarjetas del tablero.

    - `por_estado`: todos los estados, con 0 si no hay incidentes.
    - `total`: incidentes en la base.
    - `bandeja_humana`: casos que esperan a una persona (Diagnosticado + Requiere humano).
    - `requieren_humano`: los marcados Requiere humano.
    """
    por_estado = {e.value: 0 for e in Estado}
    for f in con.execute("SELECT estado, COUNT(*) AS n FROM incidentes GROUP BY estado"):
        por_estado[f["estado"]] = f["n"]
    return {
        "por_estado": por_estado,
        "total": sum(por_estado.values()),
        "bandeja_humana": por_estado[Estado.DIAGNOSTICADO.value]
        + por_estado[Estado.REQUIERE_HUMANO.value],
        "requieren_humano": por_estado[Estado.REQUIERE_HUMANO.value],
    }
