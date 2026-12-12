"""Interfaz pendiente de implementación."""

from app.esquemas import Paso
from app.politicas import Politicas

ESQUEMAS: list[dict] = []


def leer_incidente(con, incidente_id: str) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def revisar_logs(
    con, incidente_id: str, desde: int = 1, max_lineas: int = 400, redactar_texto: bool = True
) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def buscar_kb(con, consulta: str, limite: int = 3) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def consultar_historial(con, app: str, limite: int = 5) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def proponer_accion(con, ejecucion_id: int, dictamen: dict, acciones_bloqueadas: list[str]) -> dict:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def ejecutar(
    con, ejecucion_id: int, nombre: str, argumentos: dict, politicas: Politicas
) -> tuple[dict, Paso]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
