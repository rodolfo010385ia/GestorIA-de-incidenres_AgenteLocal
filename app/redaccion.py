"""Redacción de secretos antes de que el texto llegue al modelo, al tablero o a la auditoría.

Cada coincidencia se reemplaza por ``[REDACTADO:<tipo>]`` y se cuenta por tipo. Los patrones
se aplican en orden, de lo más amplio a lo más específico: una cadena de conexión se redacta
completa antes de que su correo, contraseña o IP se cuenten por separado.
"""

import ipaddress
import re
from collections.abc import Callable

TIPOS: tuple[str, ...] = (
    "cadena_conexion",
    "bearer",
    "jwt",
    "llave_api",
    "password",
    "correo",
    "ipv6",
    "ipv4",
)

# Palabras que, justo antes de un número con puntos, indican que es una versión y no una IP.
_CONTEXTO_VERSION = re.compile(
    r"(?:version|versi[oó]n|ver|release|build|v)\s*[:=]?\s*$", re.IGNORECASE
)


def _marca(tipo: str) -> str:
    return f"[REDACTADO:{tipo}]"


# Cadenas de conexión con credenciales: esquema://usuario:clave@host... El usuario puede ir
# vacío (redis://:clave@host).
_URL_CON_CREDENCIALES = re.compile(
    r"\b[a-zA-Z][a-zA-Z0-9+.\-]*://[^\s:/@\"']*:[^\s@\"'/]+@[^\s\"'<>]+"
)
# Bloque PEM de llave privada; sin línea END se redacta hasta el final del texto.
_PEM_PRIVADA = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    r"(?:[\s\S]*?-----END (?:[A-Z0-9]+ )*PRIVATE KEY-----|[\s\S]*)"
)
# Estilo ADO.NET / ODBC: Server=...;...;Password=...
_CADENA_ADO = re.compile(
    r"\b(?:server|data source|host|address|addr)\s*=[^;\n]+(?:;[^;\n]*?)*?;\s*"
    r"(?:password|pwd)\s*=[^;\n]*;?",
    re.IGNORECASE,
)
_BEARER = re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
# Authorization: Basic <base64 de usuario:clave>. Se cuenta como password.
_BASIC = re.compile(
    r"(?<![\w\-])(Basic\s+)(?!\[REDACTADO)([A-Za-z0-9+/]{6,}={0,2})(?![\w+/=])", re.IGNORECASE
)
_JWT = re.compile(r"\beyJ[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]*")
_LLAVES_CONOCIDAS = re.compile(
    r"\b(?:sk-(?:[A-Za-z0-9]+-)?[A-Za-z0-9_\-]{20,}"  # OpenAI y similares
    r"|[sr]k_(?:live|test)_[A-Za-z0-9]{10,}"  # Stripe
    r"|AKIA[0-9A-Z]{16}"  # AWS
    r"|gh[pousr]_[A-Za-z0-9]{20,}"  # GitHub
    r"|glpat-[A-Za-z0-9_\-]{20,}"  # GitLab
    r"|AIza[0-9A-Za-z_\-]{30,}"  # Google
    r"|xox[abprs]-[A-Za-z0-9\-]{10,})"  # Slack
)
# llave=valor: conserva el nombre de la llave y redacta el valor. Acepta prefijos como
# DB_PASSWORD, PGPASSWORD u OPENAI_API_KEY, la llave entre comillas de un JSON y valores entre
# comillas con espacios ("Hola 123"); las comillas se conservan para no romper el JSON.
_PREFIJO = r"(?<![\w\-])([A-Za-z0-9_\-]*"
_VALOR = (
    r"[\"']?\s*[=:]\s*)(?![\"']?\[REDACTADO)"
    r"(\"[^\"\n]+\"|'[^'\n]+'|[^\s\"'&;,]+)"
)
_LLAVE_VALOR = re.compile(
    _PREFIJO + r"(?:api[_\-]?key|apikey|access[_\-]?token|secret[_\-]?access[_\-]?key"
    r"|secret[_\-]?key|client[_\-]?secret|account[_\-]?key|private[_\-]?key|token|secret)" + _VALOR,
    re.IGNORECASE,
)
_PASSWORD = re.compile(
    _PREFIJO + r"(?:password|passwd|passphrase|pwd|contrase[ñn]a|clave)" + _VALOR, re.IGNORECASE
)
_CORREO = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
# Candidatos IPv6: hex y dos puntos (y quizá IPv4 al final); se validan con ipaddress.
_IPV6 = re.compile(
    r"(?<![\w:.])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?:\.\d{1,3}){0,3}(?![\w:])"
)
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w]|\.\d)")


def _ipv6_valida(texto: str) -> bool:
    """Valida la dirección y descarta casos como ``a::b`` (nombres de C++ o Ruby)."""
    try:
        ip = ipaddress.IPv6Address(texto)
    except ValueError:
        return False
    return ip.is_loopback or len(re.sub(r"[^0-9A-Fa-f]", "", texto)) >= 4


def _ipv4_valida(texto: str) -> bool:
    try:
        ipaddress.IPv4Address(texto)
    except ValueError:
        return False
    return True


Reemplazo = Callable[[re.Match[str]], str | None]


def _todo(tipo: str) -> Reemplazo:
    return lambda m: _marca(tipo)


def _solo_valor(tipo: str) -> Reemplazo:
    """Conserva la llave (grupo 1) y, si el valor venía entre comillas, también las comillas."""

    def reemplazo(m: re.Match[str]) -> str:
        valor = m.group(2)
        comilla = valor[0] if valor[0] in "\"'" and len(valor) > 1 and valor[-1] == valor[0] else ""
        return m.group(1) + comilla + _marca(tipo) + comilla

    return reemplazo


def _basic(m: re.Match[str]) -> str | None:
    """Evita "Basic authentication": exige un encabezado Authorization cerca o un valor que
    parezca base64 (dígitos, +, / o =)."""
    contexto = m.string[max(0, m.start() - 40) : m.start()].lower()
    if "authoriz" in contexto or re.search(r"[0-9+/=]", m.group(2)):
        return _solo_valor("password")(m)
    return None


def _ipv6(m: re.Match[str]) -> str | None:
    return _marca("ipv6") if _ipv6_valida(m.group(0)) else None


def _ipv4(m: re.Match[str]) -> str | None:
    if not _ipv4_valida(m.group(0)):
        return None
    if _CONTEXTO_VERSION.search(m.string[max(0, m.start() - 12) : m.start()]):
        return None
    return _marca("ipv4")


_REGLAS: tuple[tuple[str, re.Pattern[str], Reemplazo], ...] = (
    ("llave_api", _PEM_PRIVADA, _todo("llave_api")),
    ("cadena_conexion", _URL_CON_CREDENCIALES, _todo("cadena_conexion")),
    ("cadena_conexion", _CADENA_ADO, _todo("cadena_conexion")),
    ("bearer", _BEARER, _todo("bearer")),
    ("password", _BASIC, _basic),
    ("jwt", _JWT, _todo("jwt")),
    ("llave_api", _LLAVES_CONOCIDAS, _todo("llave_api")),
    ("llave_api", _LLAVE_VALOR, _solo_valor("llave_api")),
    ("password", _PASSWORD, _solo_valor("password")),
    ("correo", _CORREO, _todo("correo")),
    ("ipv6", _IPV6, _ipv6),
    ("ipv4", _IPV4, _ipv4),
)


def redactar(texto: str) -> tuple[str, dict[str, int]]:
    """Reemplaza correos, IPs, Bearer, llaves de API y cadenas de conexión por [REDACTADO:<tipo>].
    Devuelve el texto y el conteo por tipo."""
    conteo: dict[str, int] = {}
    for tipo, patron, reemplazo in _REGLAS:

        def sustituir(m: re.Match[str], tipo: str = tipo, reemplazo: Reemplazo = reemplazo) -> str:
            nuevo = reemplazo(m)
            if nuevo is None:
                return m.group(0)
            conteo[tipo] = conteo.get(tipo, 0) + 1
            return nuevo

        texto = patron.sub(sustituir, texto)
    return texto, conteo
