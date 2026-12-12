"""Pruebas de la guardia de salida a la red (F-04).

Ninguna prueba necesita internet: los destinos externos se bloquean antes de tocar la red,
y los permitidos usan un servidor local en 127.0.0.1.
"""

import http.server
import socket
import threading
import urllib.request
from collections.abc import Iterator

import pytest

from app import auditoria, guardia_red
from app.guardia_red import SalidaBloqueada, activar_guardia, desactivar_guardia


@pytest.fixture
def guardia() -> Iterator[list[tuple[str, dict]]]:
    """Activa la guardia, captura la auditoría y deja todo como estaba al final."""
    previo = guardia_red.guardia_activa()
    eventos: list[tuple[str, dict]] = []
    original = auditoria.registrar
    auditoria.registrar = lambda evento, **datos: eventos.append((evento, datos))
    desactivar_guardia()
    activar_guardia()
    try:
        yield eventos
    finally:
        auditoria.registrar = original
        desactivar_guardia()
        if previo is not None:
            activar_guardia(previo)


@pytest.fixture
def servidor_local() -> Iterator[int]:
    """Servidor HTTP mínimo en 127.0.0.1 con puerto libre."""

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # nombre exigido por http.server
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"local")

        def log_message(self, *args: object) -> None:
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Manejador)
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    try:
        yield srv.server_address[1]
    finally:
        srv.shutdown()
        srv.server_close()


def test_urllib_externo_bloqueado(guardia: list) -> None:
    """urllib a example.com falla con SalidaBloqueada y queda en la auditoría."""
    with pytest.raises(SalidaBloqueada):
        urllib.request.urlopen("http://example.com/", timeout=2)
    assert guardia[0][0] == "salida_bloqueada"
    assert guardia[0][1]["host"] == "example.com"


def test_urllib_local_pasa(guardia: list, servidor_local: int) -> None:
    """La misma llamada a 127.0.0.1 sí llega."""
    with urllib.request.urlopen(f"http://127.0.0.1:{servidor_local}/", timeout=5) as r:
        assert r.read() == b"local"
    with urllib.request.urlopen(f"http://localhost:{servidor_local}/", timeout=5) as r:
        assert r.read() == b"local"
    assert guardia == []


@pytest.mark.parametrize("host", ["1.1.1.1", "10.0.12.15", "2606:4700::1111", "0.0.0.0"])
def test_connect_directo_a_ip_bloqueado(guardia: list, host: str) -> None:
    """Un connect directo a una IP (sin DNS) también se bloquea, incluida una privada."""
    familia = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(familia, socket.SOCK_STREAM) as s:
        with pytest.raises(SalidaBloqueada):
            s.connect((host, 443))
        with pytest.raises(SalidaBloqueada):
            s.connect_ex((host, 443))
    assert {e for e, _ in guardia} == {"salida_bloqueada"}


def test_resolucion_bloqueada_sin_dns(guardia: list) -> None:
    """Los nombres externos no se resuelven: no sale ni la consulta DNS."""
    for llamada in (
        lambda: socket.getaddrinfo("example.com", 80),
        lambda: socket.gethostbyname("example.com"),
        lambda: socket.gethostbyname_ex("example.com"),
        lambda: socket.create_connection(("example.com", 80), timeout=1),
    ):
        with pytest.raises(SalidaBloqueada):
            llamada()
    assert len(guardia) == 4


def test_udp_sendto_bloqueado(guardia: list) -> None:
    """Un datagrama UDP a un DNS público se bloquea."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        with pytest.raises(SalidaBloqueada):
            s.sendto(b"x", ("8.8.8.8", 53))
        with pytest.raises(SalidaBloqueada):
            s.sendto(b"x", 0, ("8.8.8.8", 53))


def test_udp_sendmsg_bloqueado(guardia: list) -> None:
    """Compuerta A (T07): sendmsg con dirección también pasa por la guardia."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        with pytest.raises(SalidaBloqueada):
            s.sendmsg([b"x"], [], 0, ("8.8.8.8", 53))
        # A loopback sí sale (un datagrama UDP no necesita a nadie escuchando).
        assert s.sendmsg([b"x"], [], 0, ("127.0.0.1", 9)) == 1


def test_resolucion_local_permitida(guardia: list) -> None:
    """localhost resuelve y solo devuelve direcciones permitidas."""
    resultados = socket.getaddrinfo("localhost", 8000, proto=socket.IPPROTO_TCP)
    assert resultados
    assert {r[4][0] for r in resultados} <= {"127.0.0.1", "::1"}
    assert socket.gethostbyname("127.0.0.1") == "127.0.0.1"


def test_unix_socket_permitido(guardia: list) -> None:
    """Los sockets locales de Unix no salen de la máquina y se permiten."""
    a, b = socket.socketpair()
    with a, b:
        a.sendall(b"hola")
        assert b.recv(4) == b"hola"


def test_auditoria_no_implementada_no_rompe(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con el stub de F-07 (NotImplementedError) la guardia sigue bloqueando."""

    def stub(evento: str, **datos: object) -> None:
        raise NotImplementedError

    previo = guardia_red.guardia_activa()
    monkeypatch.setattr(auditoria, "registrar", stub)
    activar_guardia()
    try:
        with pytest.raises(SalidaBloqueada):
            socket.getaddrinfo("example.com", 443)
    finally:
        desactivar_guardia()
        if previo is not None:
            activar_guardia(previo)


def test_activar_es_idempotente_y_desactivar_restaura() -> None:
    """Activar dos veces no anida envolturas; desactivar deja socket como estaba."""
    previo = guardia_red.guardia_activa()
    desactivar_guardia()
    originales = (socket.socket.connect, socket.create_connection, socket.getaddrinfo)
    try:
        activar_guardia()
        envuelto = socket.socket.connect
        activar_guardia(("127.0.0.1",))
        assert socket.socket.connect is envuelto
        assert guardia_red.guardia_activa() == ("127.0.0.1",)
        with pytest.raises(SalidaBloqueada):
            socket.getaddrinfo("localhost", 80)
        desactivar_guardia()
        assert guardia_red.guardia_activa() is None
        assert (socket.socket.connect, socket.create_connection, socket.getaddrinfo) == originales
    finally:
        desactivar_guardia()
        if previo is not None:
            activar_guardia(previo)


def test_lista_vacia_rechazada() -> None:
    """Una guardia sin hosts permitidos es un error de configuración."""
    with pytest.raises(ValueError):
        activar_guardia(())


@pytest.mark.parametrize(
    "host", ["127.0.0.1", "LOCALHOST", "localhost.", "::1", "[::1]", "0:0:0:0:0:0:0:1"]
)
def test_formas_de_loopback(guardia: list, host: str) -> None:
    """Las variantes de escritura de los hosts permitidos se reconocen."""
    assert guardia_red._es_permitido(host)


@pytest.mark.parametrize("host", ["127.0.0.2", "localhost.example.com", "::ffff:8.8.8.8", ""])
def test_parecidos_a_loopback_bloqueados(guardia: list, host: str) -> None:
    """Hosts que se parecen a los permitidos no pasan."""
    assert not guardia_red._es_permitido(host)
