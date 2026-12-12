"""Interfaz pendiente de implementación."""


class SalidaBloqueada(Exception):
    """Conexión de salida no permitida."""


def activar_guardia(permitidos: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")) -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError


def desactivar_guardia() -> None:
    """Pendiente de implementación por la feature dueña."""
    raise NotImplementedError
