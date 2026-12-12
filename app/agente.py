"""Interfaz pendiente de implementación."""

from app.esquemas import Dictamen, Incidente, Modo, ResultadoRevision
from app.llm import ClienteLLM
from app.politicas import Politicas


def run_incidente(
    con, incidente_id: str, cliente: ClienteLLM, politicas: Politicas, modo: Modo = "pasos"
) -> tuple[Dictamen | None, ResultadoRevision]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def revisar(
    d: Dictamen | None, inc: Incidente, politicas: Politicas, lineas_log: set[int]
) -> ResultadoRevision:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
