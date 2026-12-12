"""Interfaz pendiente de implementación."""


class ClienteLLM:
    """Cliente del modelo local, pendiente de F-03."""

    def __init__(
        self, url: str = "http://127.0.0.1:8000/v3", modelo: str = "qwen3-4b", timeout_s: int = 120
    ):
        """Configura el cliente."""
        raise NotImplementedError

    def chat(
        self,
        mensajes: list[dict],
        herramientas: list[dict] | None = None,
        temperatura: float = 0.0,
        max_tokens: int = 1024,
    ) -> dict:
        """Solicita una respuesta al modelo."""
        raise NotImplementedError

    def salud(self) -> bool:
        """Consulta la disponibilidad del modelo."""
        raise NotImplementedError
