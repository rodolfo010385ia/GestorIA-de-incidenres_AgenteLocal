"""Interfaz pendiente de implementación."""

import threading


def un_paso(con, cliente, politicas) -> str | None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def un_intervalo(con, cliente, politicas) -> list[str]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def piloto(con, cliente, politicas, detener: threading.Event) -> list[str]:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
