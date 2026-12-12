"""Triage local: obtiene evidencia, valida la propuesta y deja la decisión a una persona."""

import json
import logging
import re
import sqlite3
from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from app import auditoria, db, herramientas
from app.esquemas import Dictamen, Ejecucion, Estado, Incidente, Modo, ResultadoRevision
from app.llm import ClienteLLM
from app.politicas import Politicas
from app.redaccion import redactar

_SISTEMA = Path(__file__).with_name("prompts") / "sistema.md"
_ERROR = re.compile(r"ERROR|FATAL|Exception|Caused by", re.IGNORECASE)
_LECTURAS = ("leer_incidente", "revisar_logs")
_PROPONER = "proponer_accion"
_log = logging.getLogger(__name__)


def revisar(
    d: Dictamen | None, inc: Incidente, politicas: Politicas, lineas_log: set[int]
) -> ResultadoRevision:
    """Aplica RF-09 en orden de prioridad; conserva la severidad alta reportada."""
    motivo = None
    if d is None:
        motivo = "json_invalido"
    elif {inc.severidad_reportada, d.severidad}.intersection(politicas.severidades_a_humano):
        motivo = "severidad"
    elif d.accion_bloqueada:
        motivo = "accion_bloqueada"
    elif d.linea_log is not None and d.linea_log not in lineas_log:
        motivo = "cita_invalida"
    elif d.confianza < politicas.umbral_confianza:
        motivo = "confianza"
    return ResultadoRevision(requiere_humano=motivo is not None, motivo=motivo)


@dataclass
class _Observacion:
    nombre: str
    texto: str
    # Posición del final de cada línea en el texto compacto, antes de recortar el historial.
    finales: dict[int, int] = field(default_factory=dict)


def _resumir(nombre: str, resultado: dict) -> _Observacion:
    if nombre == "revisar_logs" and "lineas" in resultado:
        lineas = resultado["lineas"]
        # Conserva primero los errores con sus vecinos: una ráfaga de WARN puede precederlos.
        errores = [i for i, linea in enumerate(lineas) if _ERROR.search(linea["texto"])]
        avisos = [i for i, linea in enumerate(lineas) if "WARN" in linea["texto"].upper()]
        indices = dict.fromkeys(
            vecino
            for i in [*errores, *avisos]
            for vecino in range(max(0, i - 1), min(i + 2, len(lineas)))
        )
        texto = ""
        finales = {}
        for i in indices:
            n = lineas[i]["n"]
            linea = f"{n}: {redactar(lineas[i]['texto'])[0][:400]}\n"
            if len(texto) + len(linea) > 2000:
                break
            texto += linea
            finales[n] = len(texto)
        return _Observacion(nombre, texto or "Sin líneas de error o advertencia.", finales)
    if "resultados" in resultado:
        resultado = {
            "resultados": [
                {"runbook": fila["runbook"], "fragmento": fila["fragmento"][:600]}
                for fila in resultado["resultados"]
            ]
        }
    if nombre == "leer_incidente" and "incidente" in resultado:
        inc = resultado["incidente"]
        app = resultado["app"] or {}
        resultado = {
            "app": app.get("nombre", inc["app_reportada"]),
            "severidad": inc["severidad_reportada"],
            "titulo": inc["titulo"],
            "descripcion": inc["descripcion"],
            "runbook": app.get("runbook"),
        }
    texto = redactar(json.dumps(resultado, ensure_ascii=False))[0]
    return _Observacion(redactar(nombre)[0][:80], texto[:1200])


def _mensajes(
    sistema: str, orden: str, historial: list[_Observacion], esquemas: list[dict]
) -> tuple[list[dict], set[int]]:
    """Presupuesta también esquemas y envoltorios; conserva el principio de cada resultado."""
    mensajes = [{"role": "system", "content": sistema}, {"role": "user", "content": ""}]
    textos = [obs.texto for obs in historial]

    def componer() -> int:
        datos = [f"{obs.nombre}:\n{t}" for obs, t in zip(historial, textos, strict=True) if t]
        mensajes[1]["content"] = "\n\n".join([*datos, orden])
        return len(json.dumps([esquemas, mensajes], ensure_ascii=False))

    # Primero comprime los más viejos conservando una muestra. Reserva margen para la plantilla.
    exceso = componer() - 5800
    for minimo in (400, 0):
        for i, texto in enumerate(textos):
            if exceso <= 0:
                break
            limite = max(minimo, len(texto) - exceso)
            textos[i] = texto[:limite]
            if historial[i].finales and limite < len(texto):
                textos[i] = textos[i][: textos[i].rfind("\n") + 1]
            exceso = componer() - 5800
    vistas = {
        n
        for obs, texto in zip(historial, textos, strict=True)
        for n, fin in obs.finales.items()
        if fin <= len(texto)
    }
    return mensajes, vistas


def _argumentos(funcion: dict, incidente_id: str) -> dict | str:
    """Vincula las lecturas y la propuesta al caso tomado, incluso si el modelo cambia el id."""
    try:
        args = json.loads(funcion["arguments"])
    except (TypeError, ValueError):
        return ""  # ejecutar audita el intento y devuelve un error de validación sin el texto crudo
    if not isinstance(args, dict):
        return ""
    if funcion["name"] == _PROPONER:
        args["incidente"] = incidente_id
    elif funcion["name"] in _LECTURAS and "incidente_id" in args:
        args["incidente_id"] = incidente_id
    return args


class _SinPropuesta(Exception):
    """El modelo terminó o agotó los pasos sin entregar un dictamen."""


def _diagnosticar(
    con: sqlite3.Connection, ej: Ejecucion, cliente: ClienteLLM, politicas: Politicas
) -> tuple[Dictamen | None, set[int]]:
    esquemas = [e for e in herramientas.ESQUEMAS if e["function"]["name"] in politicas.herramientas]
    sistema = _SISTEMA.read_text(encoding="utf-8").strip()
    historial: list[_Observacion] = []
    vistas: set[int] = set()
    pasos = 0

    def ejecutar(nombre: str, argumentos: dict | str) -> tuple[dict, bool]:
        nonlocal pasos
        res, paso = herramientas.ejecutar(con, ej.id, nombre, argumentos, politicas)
        pasos = paso.n
        if res.get("error") == "La herramienta falló":
            raise RuntimeError("Fallo interno de herramienta")
        return res, paso.permitido

    for nombre in _LECTURAS:
        if nombre in politicas.herramientas and pasos < politicas.max_pasos - 1:
            res, _ = ejecutar(nombre, {"incidente_id": ej.incidente_id})
            historial.append(_resumir(nombre, res))

    reintento = False
    ms_modelo = 0
    primera = True
    while pasos < politicas.max_pasos:
        orden = f"Analiza {redactar(ej.incidente_id)[0]}. "
        if reintento:
            orden += "Corrige el error de validación y llama a proponer_accion ahora."
        elif pasos == politicas.max_pasos - 1:
            orden += "Último paso: llama a proponer_accion ahora."
        else:
            orden += "Elige la siguiente herramienta según los resultados anteriores."
        mensajes, visibles = _mensajes(sistema, orden, historial, esquemas)
        respuesta = cliente.chat(mensajes, esquemas, temperatura=0, max_tokens=512)
        vistas.update(visibles)
        if primera:
            ej.ttft_ms = respuesta.get("ttft_ms")
            primera = False
        ej.tokens_generados += respuesta.get("tokens_generados", 0)
        ms_modelo += respuesta.get("latencia_ms", 0)
        if ms_modelo:
            ej.tokens_por_s = 1000 * ej.tokens_generados / ms_modelo

        es_correccion = reintento
        if not respuesta["tool_calls"]:
            if reintento:
                return None, vistas
            raise _SinPropuesta
        for llamada in respuesta["tool_calls"]:
            funcion = llamada["function"]
            nombre = funcion["name"]
            res, permitido = ejecutar(nombre, _argumentos(funcion, ej.incidente_id))
            if nombre == _PROPONER and permitido:
                if "error" not in res:
                    return Dictamen.model_validate(res), vistas
                if reintento or pasos == politicas.max_pasos:
                    return None, vistas
                reintento = True
                historial.append(_resumir(nombre, res))
                break  # El modelo debe recibir el error antes de intentar otra propuesta.
            historial.append(_resumir(nombre, res))
            if pasos == politicas.max_pasos:
                break
        if es_correccion:
            return None, vistas
    raise _SinPropuesta


class _EscriturasPendientes(nullcontext):
    """Las escrituras de db usan `with con`; el cierre las confirma juntas al cambiar el estado."""

    def __init__(self, con: sqlite3.Connection) -> None:
        super().__init__(con)
        self.execute = con.execute


def _finalizar(
    con: sqlite3.Connection,
    ej: Ejecucion,
    estado: Estado,
    d: Dictamen | None,
    revision: ResultadoRevision,
    inicio: float,
) -> None:
    # Un fallo en métricas o transición revierte también el dictamen. cambiar_estado usa
    # la conexión real para confirmar toda la transacción antes de auditarla.
    with con:
        pendientes = _EscriturasPendientes(con)
        if d is not None:
            db.guardar_dictamen(pendientes, ej.id, d, revision)
        if ej.id is not None:
            db.cerrar_ejecucion(
                pendientes,
                ej.id,
                estado=estado,
                ttft_ms=ej.ttft_ms,
                tokens_generados=ej.tokens_generados,
                tokens_por_s=ej.tokens_por_s,
                latencia_ms=round((perf_counter() - inicio) * 1000),
                json_valido=d is not None,
            )
        db.cambiar_estado(con, ej.incidente_id, estado, "agente", revision.motivo or "")
    if d is not None:
        _auditar_dictamen(ej, d, revision)


def _auditar_dictamen(ej: Ejecucion, d: Dictamen, revision: ResultadoRevision) -> None:
    """Deja el evento `dictamen` sin texto libre; un fallo de auditoría no deshace el triage."""
    try:
        auditoria.registrar(
            "dictamen",
            incidente_id=ej.incidente_id,
            ejecucion_id=ej.id,
            modelo=ej.modelo,
            severidad=d.severidad,
            confianza=d.confianza,
            linea_log=d.linea_log,
            accion_bloqueada=d.accion_bloqueada,
            requiere_humano=revision.requiere_humano,
            motivo=revision.motivo,
        )
    except NotImplementedError:  # F-07 aún no existe
        pass
    except Exception:
        _log.warning("No se pudo auditar el dictamen", exc_info=True)


def run_incidente(
    con,
    incidente_id: str,
    cliente: ClienteLLM,
    politicas: Politicas,
    modo: Modo = "pasos",
) -> tuple[Dictamen | None, ResultadoRevision]:
    """Toma un incidente nuevo y registra el diagnóstico, su revisión y las métricas."""
    inicio = perf_counter()
    ej = Ejecucion(
        incidente_id=incidente_id, modo=modo, modelo=cliente.modelo, inicio=datetime.now(UTC)
    )
    db.cambiar_estado(con, incidente_id, Estado.EN_ANALISIS, actor="agente")
    try:
        ej.id = db.abrir_ejecucion(con, ej)
        inc = db.obtener_incidente(con, incidente_id)
        d, vistas = _diagnosticar(con, ej, cliente, politicas)
        revision = revisar(d, inc, politicas, vistas)
        estado = Estado.REQUIERE_HUMANO if revision.requiere_humano else Estado.DIAGNOSTICADO
        _finalizar(con, ej, estado, d, revision, inicio)
    except Exception as exc:
        # Las excepciones del cliente pueden incluir el prompt. Registra solo su tipo.
        _log.warning("No se completó el triage (%s)", type(exc).__name__)
        d = None
        estado = Estado.ERROR
        revision = ResultadoRevision(requiere_humano=True, motivo="error")
        _finalizar(con, ej, estado, d, revision, inicio)
    return d, revision
