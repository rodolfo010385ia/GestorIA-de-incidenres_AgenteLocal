"""Interfaz pendiente de implementación."""

from pydantic import BaseModel

from app.esquemas import Modo


class Politicas(BaseModel):
    host: str
    guardia_activa: bool
    redaccion_activa: bool
    herramientas: list[str]
    rutas_lectura: list[str]
    rutas_escritura: list[str]
    acciones_bloqueadas: list[str]
    severidades_a_humano: list[str]
    umbral_confianza: float
    modo: Modo
    intervalo_s: int
    lote: int
    max_pasos: int
    modelo_activo: str


def cargar_politicas(
    bloqueada: str = "politicas/bloqueada.yaml", ajustable: str = "politicas/ajustable.yaml"
) -> Politicas:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def guardar_ajustable(cambios: dict, ruta: str = "politicas/ajustable.yaml") -> Politicas:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
