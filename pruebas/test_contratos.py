"""Comprueba las firmas públicas acordadas entre features."""

import importlib
import inspect

import pytest

CONTRATOS = {
    "agente": [
        (
            "run_incidente",
            "con, incidente_id: str, cliente: ClienteLLM, politicas: Politicas, modo: "
            'Modo = "pasos"',
            "tuple[Dictamen | None, ResultadoRevision]",
        ),
        (
            "revisar",
            "d: Dictamen | None, inc: Incidente, politicas: Politicas, lineas_log: set[int]",
            "ResultadoRevision",
        ),
    ],
    "auditoria": [
        ("registrar", "evento: str, **datos", "None"),
        ("leer", "evento: str | None = None, limite: int = 200", "list[dict]"),
    ],
    "db": [
        ("conectar", 'ruta: str = "estado.db"', "sqlite3.Connection"),
        ("crear_esquema", "con", "None"),
        ("cargar_semilla", 'con, carpeta_datos: str = "datos"', "dict[str, int]"),
        ("obtener_app", "con, nombre_o_id: str", "App | None"),
        ("obtener_incidente", "con, incidente_id: str", "Incidente"),
        ("listar_incidentes", "con, estado: Estado | None = None", "list[Incidente]"),
        ("siguiente_nuevo", "con", "Incidente | None"),
        (
            "cambiar_estado",
            'con, incidente_id: str, nuevo: Estado, actor: str, nota: str = ""',
            "None",
        ),
        ("recuperar_en_analisis", "con", "int"),
        ("abrir_ejecucion", "con, ej: Ejecucion", "int"),
        ("cerrar_ejecucion", "con, ejecucion_id: int, **campos", "None"),
        ("registrar_paso", "con, paso: Paso", "None"),
        ("guardar_dictamen", "con, ejecucion_id: int, d: Dictamen, r: ResultadoRevision", "int"),
        ("ultimo_dictamen", "con, incidente_id: str", "tuple[Dictamen, ResultadoRevision] | None"),
        ("pasos_de", "con, incidente_id: str", "list[Paso]"),
        ("buscar_runbooks", "con, consulta: str, limite: int = 3", "list[dict]"),
        ("historial_app", "con, app: str, limite: int = 5", "list[dict]"),
        (
            "registrar_revision",
            'con, dictamen_id: int, revisor: str, decision: Decision, comentario: str = ""',
            "None",
        ),
        ("kpis", "con", "dict"),
    ],
    "guardia_red": [
        (
            "activar_guardia",
            'permitidos: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")',
            "None",
        ),
        ("desactivar_guardia", "", "None"),
    ],
    "herramientas": [
        ("leer_incidente", "con, incidente_id: str", "dict"),
        (
            "revisar_logs",
            "con, incidente_id: str, desde: int = 1, max_lineas: int = 400, "
            "redactar_texto: bool = True",
            "dict",
        ),
        ("buscar_kb", "con, consulta: str, limite: int = 3", "dict"),
        ("consultar_historial", "con, app: str, limite: int = 5", "dict"),
        (
            "proponer_accion",
            "con, ejecucion_id: int, dictamen: dict, acciones_bloqueadas: list[str]",
            "dict",
        ),
        (
            "ejecutar",
            "con, ejecucion_id: int, nombre: str, argumentos: dict, politicas: Politicas",
            "tuple[dict, Paso]",
        ),
    ],
    "llm": [
        (
            "__init__",
            'self, url: str = "http://127.0.0.1:8000/v3", modelo: str = "qwen3-4b", '
            "timeout_s: int = 120",
            None,
        ),
        (
            "chat",
            "self, mensajes: list[dict], herramientas: list[dict] | None = None, "
            "temperatura: float = 0.0, max_tokens: int = 1024",
            "dict",
        ),
        ("salud", "self", "bool"),
    ],
    "metricas": [
        ("instantanea", "", "dict"),
        ("resumen_latencias", "con, ultimos: int = 50", "dict"),
        ("perfil_maquina", "", "dict"),
    ],
    "modos": [
        ("un_paso", "con, cliente, politicas", "str | None"),
        ("un_intervalo", "con, cliente, politicas", "list[str]"),
        ("piloto", "con, cliente, politicas, detener: threading.Event", "list[str]"),
    ],
    "politicas": [
        (
            "cargar_politicas",
            'bloqueada: str = "politicas/bloqueada.yaml", ajustable: str = '
            '"politicas/ajustable.yaml"',
            "Politicas",
        ),
        ("guardar_ajustable", 'cambios: dict, ruta: str = "politicas/ajustable.yaml"', "Politicas"),
    ],
    "redaccion": [("redactar", "texto: str", "tuple[str, dict[str, int]]")],
}


@pytest.mark.parametrize(
    ("modulo", "nombre", "argumentos", "retorno"),
    [(m, n, a, r) for m, funciones in CONTRATOS.items() for n, a, r in funciones],
)
def test_firma(modulo: str, nombre: str, argumentos: str, retorno: str | None) -> None:
    """Detecta cambios en nombres, valores por defecto y anotaciones."""
    modulo_obj = importlib.import_module(f"app.{modulo}")
    objeto = (
        getattr(modulo_obj.ClienteLLM, nombre) if modulo == "llm" else getattr(modulo_obj, nombre)
    )
    espacio = vars(modulo_obj).copy()
    anotacion = f" -> {retorno}" if retorno else ""
    exec(f"def esperado({argumentos}){anotacion}: pass", espacio)
    assert inspect.signature(objeto) == inspect.signature(espacio["esperado"])
