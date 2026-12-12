"""Paquete del gestor de incidentes.

Al importarse activa la guardia de salida: el proceso solo habla con loopback. Se activa
siempre, sin leer las políticas, para que un YAML ausente o dañado no la deje apagada.
"""

from app.guardia_red import activar_guardia

activar_guardia()
