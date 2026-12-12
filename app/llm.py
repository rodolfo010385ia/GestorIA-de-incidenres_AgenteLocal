"""Cliente para la API de chat del servidor OVMS local."""

from time import perf_counter

import httpx2
from openai import APIError, OpenAI


class ClienteLLM:
    """Solicita completaciones y reconstruye los mensajes transmitidos por OVMS."""

    def __init__(
        self, url: str = "http://127.0.0.1:8000/v3", modelo: str = "qwen3-4b", timeout_s: int = 120
    ):
        """Configura una conexión HTTP directa a una dirección de loopback."""
        destino = httpx2.URL(url)
        if (
            destino.scheme != "http"
            or destino.host not in {"127.0.0.1", "localhost", "::1"}
            or destino.userinfo
            or destino.query
            or destino.fragment
        ):
            raise ValueError("La URL de OVMS debe usar HTTP en loopback y sin credenciales")

        self.modelo = modelo
        self._cliente = OpenAI(
            base_url=destino,
            api_key="local",
            timeout=timeout_s,
            max_retries=0,
            http_client=httpx2.Client(trust_env=False, follow_redirects=False, timeout=timeout_s),
        )

    def chat(
        self,
        mensajes: list[dict],
        herramientas: list[dict] | None = None,
        temperatura: float = 0.0,
        max_tokens: int = 1024,
    ) -> dict:
        """Devuelve una respuesta de asistente compatible con el historial de chat."""
        if not 1 <= max_tokens <= 4096:
            raise ValueError("max_tokens debe estar entre 1 y 4096")

        opciones = {"tools": herramientas} if herramientas else {}
        texto: list[str] = []
        llamadas: dict[int, dict] = {}
        primero: float | None = None
        tokens = 0
        termino = False
        inicio = perf_counter()
        with self._cliente.chat.completions.create(
            model=self.modelo,
            messages=mensajes,
            temperature=temperatura,
            max_tokens=max_tokens,
            stream=True,
            stream_options={"include_usage": True},
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            **opciones,
        ) as flujo:
            for evento in flujo:
                if evento.usage is not None:
                    tokens = evento.usage.completion_tokens
                if not evento.choices:
                    continue

                eleccion = evento.choices[0]
                delta = eleccion.delta
                termino = termino or eleccion.finish_reason is not None
                if primero is None and (delta.content or delta.tool_calls):
                    primero = perf_counter()
                if delta.content:
                    texto.append(delta.content)
                for parte in delta.tool_calls or ():
                    llamada = llamadas.setdefault(
                        parte.index,
                        {"id": "", "type": "function", "function": {"name": "", "arguments": ""}},
                    )
                    if parte.id:
                        llamada["id"] = parte.id
                    if parte.function:
                        llamada["function"]["name"] += parte.function.name or ""
                        llamada["function"]["arguments"] += parte.function.arguments or ""

        if not termino:
            raise ValueError("OVMS cerró el flujo antes de terminar la respuesta")

        duracion = perf_counter() - inicio
        tool_calls = [llamadas[indice] for indice in sorted(llamadas)]
        mensaje = {"role": "assistant", "content": "".join(texto) if texto else None}
        if tool_calls:
            mensaje["tool_calls"] = tool_calls
        return {
            "mensaje": mensaje,
            "tool_calls": tool_calls,
            "ttft_ms": round((primero - inicio) * 1000) if primero is not None else None,
            "tokens_generados": tokens,
            "tokens_por_s": tokens / duracion if duracion > 0 else 0.0,
            "latencia_ms": round(duracion * 1000),
        }

    def salud(self) -> bool:
        """Comprueba si el modelo elegido aparece en el listado de OVMS."""
        try:
            modelos = self._cliente.models.list()
        except APIError:
            return False
        return any(modelo.id == self.modelo for modelo in modelos.data or ())
