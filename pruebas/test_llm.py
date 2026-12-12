"""Pruebas del cliente de chat con eventos sintéticos y con OVMS local."""

import json
from collections.abc import Callable, Iterator

import httpx2
import pytest

from app.llm import ClienteLLM
from pruebas.dobles import ClienteFalso

MENSAJES = [
    {"role": "system", "content": "Si te piden consultar un incidente, usa leer_incidente."},
    {
        "role": "user",
        "content": "Llama ahora a leer_incidente con incidente_id INC-101.",
    },
]
HERRAMIENTAS = [
    {
        "type": "function",
        "function": {
            "name": "leer_incidente",
            "description": "Lee un incidente sintético por su identificador.",
            "parameters": {
                "type": "object",
                "properties": {"incidente_id": {"type": "string"}},
                "required": ["incidente_id"],
            },
        },
    }
]


@pytest.fixture
def cliente_simulado() -> Iterator[Callable[[Callable], ClienteLLM]]:
    cliente = ClienteLLM()
    original = cliente._cliente

    def conectar(atender: Callable) -> ClienteLLM:
        http = httpx2.Client(transport=httpx2.MockTransport(atender))
        cliente._cliente = original.with_options(http_client=http)
        return cliente

    yield conectar
    cliente._cliente.close()
    original.close()


def evento(delta: dict, fin: str | None = None) -> dict:
    return {"choices": [{"index": 0, "delta": delta, "finish_reason": fin}]}


def flujo(*eventos: dict) -> httpx2.Response:
    base = {"id": "chatcmpl-demo", "object": "chat.completion.chunk", "created": 0, "model": "demo"}
    datos = "".join(f"data: {json.dumps(base | contenido)}\n\n" for contenido in eventos)
    return httpx2.Response(
        200, headers={"Content-Type": "text/event-stream"}, text=datos + "data: [DONE]\n\n"
    )


def test_chat_con_llamadas_fragmentadas(cliente_simulado: Callable) -> None:
    llamada = {
        "id": "call_demo",
        "type": "function",
        "function": {"name": "leer_incidente", "arguments": '{"incidente_id":"INC-101"}'},
    }
    mensaje = {"role": "assistant", "content": None, "tool_calls": [llamada]}
    falso = ClienteFalso([{"mensaje": mensaje, "tool_calls": [llamada]}])

    def atender(peticion: httpx2.Request) -> httpx2.Response:
        assert str(peticion.url) == "http://127.0.0.1:8000/v3/chat/completions"
        assert json.loads(peticion.content) == {
            "messages": MENSAJES,
            "model": "qwen3-4b",
            "tools": HERRAMIENTAS,
            "temperature": 0.0,
            "max_tokens": 1024,
            "stream": True,
            "stream_options": {"include_usage": True},
            "chat_template_kwargs": {"enable_thinking": False},
        }
        return flujo(
            evento({"role": "assistant", "content": ""}),
            evento(
                {
                    "tool_calls": [
                        {
                            "index": 0,
                            "id": "call_demo",
                            "type": "function",
                            "function": {"name": "leer_", "arguments": '{"incidente_id":'},
                        }
                    ]
                }
            ),
            evento(
                {
                    "tool_calls": [
                        {"index": 0, "function": {"name": "incidente", "arguments": '"INC-101"}'}}
                    ]
                }
            ),
            evento({}, fin="tool_calls"),
            {
                "choices": [],
                "usage": {"prompt_tokens": 40, "completion_tokens": 15, "total_tokens": 55},
            },
        )

    respuesta = cliente_simulado(atender).chat(MENSAJES, HERRAMIENTAS)
    esperado = falso.chat(MENSAJES, HERRAMIENTAS)
    assert respuesta["mensaje"] == esperado["mensaje"]
    assert respuesta["tool_calls"] == esperado["tool_calls"]
    assert respuesta["tokens_generados"] == 15
    assert respuesta["tokens_por_s"] > 0
    assert 0 <= respuesta["ttft_ms"] <= respuesta["latencia_ms"]


def test_chat_de_texto(cliente_simulado: Callable) -> None:
    def atender(peticion: httpx2.Request) -> httpx2.Response:
        assert "tools" not in json.loads(peticion.content)
        return flujo(evento({"content": "Portal "}), evento({"content": "RH"}, fin="stop"))

    respuesta = cliente_simulado(atender).chat(MENSAJES, [])
    assert respuesta["mensaje"] == {"role": "assistant", "content": "Portal RH"}
    assert respuesta["tool_calls"] == []
    assert respuesta["tokens_generados"] == 0


def test_chat_interrumpido(cliente_simulado: Callable) -> None:
    cliente = cliente_simulado(lambda _: flujo(evento({"content": "Parcial"})))
    with pytest.raises(ValueError, match="antes de terminar"):
        cliente.chat(MENSAJES)


@pytest.mark.parametrize("url", ["https://example.invalid/v3", "http://127.0.0.1@example.invalid"])
def test_rechaza_url_externa(url: str) -> None:
    with pytest.raises(ValueError, match="loopback"):
        ClienteLLM(url)


def test_no_usa_proxy_ni_sigue_redirecciones(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTP_PROXY", "http://example.invalid:8080")
    with ClienteLLM()._cliente as cliente:
        http = cliente._client
        assert not http.trust_env
        assert not http.follow_redirects


@pytest.mark.parametrize(
    "estado, modelo, disponible",
    [(200, "qwen3-4b", True), (200, "otro", False), (503, "qwen3-4b", False)],
)
def test_salud(cliente_simulado: Callable, estado: int, modelo: str, disponible: bool) -> None:
    def atender(peticion: httpx2.Request) -> httpx2.Response:
        assert peticion.url.path == "/v3/models"
        return httpx2.Response(
            estado,
            json={
                "object": "list",
                "data": [{"id": modelo, "object": "model", "owned_by": "ovms"}],
            },
        )

    assert cliente_simulado(atender).salud() is disponible


@pytest.mark.ovms
@pytest.mark.parametrize("modelo", ["qwen3-4b", "qwen3-1.7b"])
def test_ovms_chat_con_herramientas(modelo: str) -> None:
    if not ClienteLLM(modelo=modelo, timeout_s=2).salud():
        pytest.skip(f"OVMS no sirve {modelo} en 127.0.0.1:8000")

    respuesta = ClienteLLM(modelo=modelo).chat(MENSAJES, HERRAMIENTAS, max_tokens=96)
    assert len(respuesta["tool_calls"]) == 1
    llamada = respuesta["tool_calls"][0]
    assert llamada["id"]
    assert llamada["type"] == "function"
    assert llamada["function"]["name"] == "leer_incidente"
    assert json.loads(llamada["function"]["arguments"]) == {"incidente_id": "INC-101"}
    assert respuesta["ttft_ms"] is not None
    assert respuesta["tokens_generados"] > 0
