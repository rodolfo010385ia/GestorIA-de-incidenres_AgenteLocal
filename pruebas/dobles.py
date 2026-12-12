"""Dobles locales para pruebas sin servicios."""

import sqlite3


class ClienteFalso:
    """Entrega respuestas programadas en orden."""

    def __init__(self, respuestas: list[dict], modelo: str = "qwen3-4b") -> None:
        self.respuestas = list(respuestas)
        self.modelo = modelo  # igual que ClienteLLM: el agente lo guarda en la ejecución
        self.llamadas: list[dict] = []  # lo que recibió cada chat, para revisar el contexto

    def chat(
        self,
        mensajes: list[dict],
        herramientas: list[dict] | None = None,
        temperatura: float = 0.0,
        max_tokens: int = 1024,
    ) -> dict:
        """Devuelve la siguiente respuesta y guarda lo que recibió."""
        self.llamadas.append(
            {"mensajes": mensajes, "herramientas": herramientas, "max_tokens": max_tokens}
        )
        return self.respuestas.pop(0)

    def salud(self) -> bool:
        """El cliente falso siempre está disponible."""
        return True


def base_en_memoria() -> sqlite3.Connection:
    """Crea una conexión SQLite aislada."""
    return sqlite3.connect(":memory:")
