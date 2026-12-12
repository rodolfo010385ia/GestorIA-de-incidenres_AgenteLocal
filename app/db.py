"""Interfaz pendiente de implementación."""

import sqlite3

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


class TransicionInvalida(Exception):
    """Transición de estado no permitida."""


def conectar(ruta: str = "estado.db") -> sqlite3.Connection:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def crear_esquema(con) -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def cargar_semilla(con, carpeta_datos: str = "datos") -> dict[str, int]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def obtener_app(con, nombre_o_id: str) -> App | None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def obtener_incidente(con, incidente_id: str) -> Incidente:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def listar_incidentes(con, estado: Estado | None = None) -> list[Incidente]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def siguiente_nuevo(con) -> Incidente | None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def cambiar_estado(con, incidente_id: str, nuevo: Estado, actor: str, nota: str = "") -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def recuperar_en_analisis(con) -> int:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def abrir_ejecucion(con, ej: Ejecucion) -> int:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def cerrar_ejecucion(con, ejecucion_id: int, **campos) -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def registrar_paso(con, paso: Paso) -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def guardar_dictamen(con, ejecucion_id: int, d: Dictamen, r: ResultadoRevision) -> int:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def ultimo_dictamen(con, incidente_id: str) -> tuple[Dictamen, ResultadoRevision] | None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def pasos_de(con, incidente_id: str) -> list[Paso]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def buscar_runbooks(con, consulta: str, limite: int = 3) -> list[dict]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def historial_app(con, app: str, limite: int = 5) -> list[dict]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def registrar_revision(
    con, dictamen_id: int, revisor: str, decision: Decision, comentario: str = ""
) -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def kpis(con) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
