"""Dobles locales para pruebas sin servicios."""

import sqlite3


class ClienteFalso:
    """Entrega respuestas programadas en orden."""

    def __init__(self, respuestas: list[dict]) -> None:
        self.respuestas = list(respuestas)

    def chat(
        self,
        mensajes: list[dict],
        herramientas: list[dict] | None = None,
        temperatura: float = 0.0,
        max_tokens: int = 1024,
    ) -> dict:
        """Devuelve la siguiente respuesta."""
        return self.respuestas.pop(0)

    def salud(self) -> bool:
        """El cliente falso siempre está disponible."""
        return True


def base_en_memoria() -> sqlite3.Connection:
    """Crea una conexión SQLite aislada."""
    return sqlite3.connect(":memory:")
