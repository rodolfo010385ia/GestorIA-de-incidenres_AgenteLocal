"""Guardia de salida a la red: el proceso de Python solo habla con los hosts permitidos.

Envuelve las funciones de ``socket`` que abren conexiones o resuelven nombres. Un destino
fuera de la lista lanza ``SalidaBloqueada`` antes de tocar la red (ni siquiera hay consulta
DNS) y deja una línea ``salida_bloqueada`` en la auditoría. Los sockets Unix (AF_UNIX) se
permiten porque no salen de la máquina.
"""

import ipaddress
import socket
import threading
from typing import Any

_ORIGINALES: dict[str, Any] = {}
_permitidos: frozenset[str] | None = None
_bloqueo = threading.Lock()


class SalidaBloqueada(Exception):
    """Conexión de salida no permitida."""


def _normalizar(host: object) -> str:
    """Pasa un host a texto comparable: minúsculas, sin corchetes, punto final ni zona."""
    if isinstance(host, bytes | bytearray):
        host = bytes(host).decode("ascii", "replace")
    texto = str(host).strip().lower()
    if texto.startswith("[") and texto.endswith("]"):
        texto = texto[1:-1]
    texto = texto.split("%", 1)[0].rstrip(".")
    try:
        return str(ipaddress.ip_address(texto))
    except ValueError:
        return texto


def _es_permitido(host: object) -> bool:
    permitidos = _permitidos
    if permitidos is None:
        return True
    if host is None:  # getaddrinfo(None, ...) resuelve a direcciones locales
        return True
    return _normalizar(host) in permitidos


def _auditar(host: object, puerto: object, via: str) -> None:
    """Registra el bloqueo; un fallo de auditoría (p. ej. el stub de F-07) no lo detiene."""
    try:
        from app import auditoria

        auditoria.registrar("salida_bloqueada", host=str(host), puerto=puerto, via=via)
    except Exception:  # la auditoría nunca debe impedir el bloqueo
        pass


def _verificar(host: object, puerto: object, via: str) -> None:
    if not _es_permitido(host):
        _auditar(host, puerto, via)
        raise SalidaBloqueada(f"salida bloqueada hacia {host}:{puerto} ({via})")


def _verificar_direccion(sock: socket.socket, direccion: object, via: str) -> None:
    """Revisa la dirección de connect/sendto según la familia del socket."""
    if getattr(socket, "AF_UNIX", None) is not None and sock.family == socket.AF_UNIX:
        return
    if isinstance(direccion, tuple) and direccion:
        puerto = direccion[1] if len(direccion) > 1 else None
        _verificar(direccion[0], puerto, via)
    else:
        _verificar(direccion, None, via)


def _connect(self: socket.socket, direccion: Any) -> None:
    _verificar_direccion(self, direccion, "connect")
    return _ORIGINALES["connect"](self, direccion)


def _connect_ex(self: socket.socket, direccion: Any) -> int:
    _verificar_direccion(self, direccion, "connect_ex")
    return _ORIGINALES["connect_ex"](self, direccion)


def _sendto(self: socket.socket, datos: Any, *args: Any) -> int:
    # sendto(datos, direccion) o sendto(datos, banderas, direccion)
    if args:
        _verificar_direccion(self, args[-1], "sendto")
    return _ORIGINALES["sendto"](self, datos, *args)


def _sendmsg(self: socket.socket, buffers: Any, *args: Any) -> int:
    # sendmsg(buffers[, ancdata[, flags[, address]]]): la dirección es el cuarto argumento.
    if len(args) >= 3 and args[2] is not None:
        _verificar_direccion(self, args[2], "sendmsg")
    return _ORIGINALES["sendmsg"](self, buffers, *args)


def _create_connection(direccion: Any, *args: Any, **kwargs: Any) -> socket.socket:
    host, puerto = direccion[0], direccion[1]
    _verificar(host, puerto, "create_connection")
    return _ORIGINALES["create_connection"](direccion, *args, **kwargs)


def _getaddrinfo(host: Any, puerto: Any, *args: Any, **kwargs: Any) -> list:
    _verificar(host, puerto, "getaddrinfo")
    resultados = _ORIGINALES["getaddrinfo"](host, puerto, *args, **kwargs)
    # Si "localhost" resolviera a algo fuera de la lista, también se filtra.
    return [r for r in resultados if not isinstance(r[4], tuple) or _es_permitido(r[4][0])]


def _gethostbyname(host: Any) -> str:
    _verificar(host, None, "gethostbyname")
    return _ORIGINALES["gethostbyname"](host)


def _gethostbyname_ex(host: Any) -> tuple:
    _verificar(host, None, "gethostbyname_ex")
    return _ORIGINALES["gethostbyname_ex"](host)


_METODOS = {
    "connect": _connect,
    "connect_ex": _connect_ex,
    "sendto": _sendto,
    "sendmsg": _sendmsg,
}
_FUNCIONES = {
    "create_connection": _create_connection,
    "getaddrinfo": _getaddrinfo,
    "gethostbyname": _gethostbyname,
    "gethostbyname_ex": _gethostbyname_ex,
}


def activar_guardia(permitidos: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")) -> None:
    """Instala la guardia (o actualiza la lista de hosts si ya estaba activa)."""
    global _permitidos
    if not permitidos:
        raise ValueError("La guardia necesita al menos un host permitido")
    with _bloqueo:
        _permitidos = frozenset(_normalizar(h) for h in permitidos)
        if _ORIGINALES:
            return
        for nombre, envoltura in _METODOS.items():
            _ORIGINALES[nombre] = getattr(socket.socket, nombre)
            setattr(socket.socket, nombre, envoltura)
        for nombre, envoltura in _FUNCIONES.items():
            _ORIGINALES[nombre] = getattr(socket, nombre)
            setattr(socket, nombre, envoltura)


def desactivar_guardia() -> None:
    """Restaura las funciones originales de ``socket``. Solo para pruebas."""
    global _permitidos
    with _bloqueo:
        for nombre in _METODOS:
            if nombre in _ORIGINALES:
                setattr(socket.socket, nombre, _ORIGINALES.pop(nombre))
        for nombre in _FUNCIONES:
            if nombre in _ORIGINALES:
                setattr(socket, nombre, _ORIGINALES.pop(nombre))
        _permitidos = None


def guardia_activa() -> tuple[str, ...] | None:
    """Devuelve los hosts permitidos si la guardia está activa, o ``None``."""
    return tuple(sorted(_permitidos)) if _permitidos is not None else None
