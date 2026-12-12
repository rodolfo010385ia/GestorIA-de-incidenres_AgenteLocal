"""Comprueba que la guardia impide resolver un destino externo y audita el intento."""

import json
import socket
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app import auditoria  # noqa: E402
from app.guardia_red import SalidaBloqueada, activar_guardia  # noqa: E402


def probar_salida() -> dict:
    """Usa un dominio reservado y verifica el evento nuevo de la guardia."""
    activar_guardia()
    host, puerto = "prueba-salida.invalid", 443
    previo = auditoria.leer("salida_bloqueada", limite=1)
    try:
        socket.create_connection((host, puerto), timeout=1).close()
    except SalidaBloqueada:
        eventos = auditoria.leer("salida_bloqueada", limite=len(previo) + 1)
        if not eventos or (previo and eventos == previo):
            raise RuntimeError(
                "La guardia bloqueó la salida, pero no dejó un evento nuevo"
            ) from None
        evento = eventos[-1]
        if evento["datos"].get("host") == host and evento["datos"].get("puerto") == puerto:
            return evento
        raise RuntimeError("El evento de auditoría no corresponde al destino de prueba") from None
    raise RuntimeError("La guardia permitió una conexión a un destino fuera de loopback")


if __name__ == "__main__":
    print(json.dumps(probar_salida(), indent=2, ensure_ascii=False))
