"""Políticas bloqueada y ajustable.

``politicas/bloqueada.yaml`` fija lo que la app no puede cambiar (host, guardia, redacción,
herramientas, rutas, acciones bloqueadas y reglas de revisión humana); solo cambia con un
commit revisado. ``politicas/ajustable.yaml`` guarda lo que el operador ajusta desde el
tablero. Una llave bloqueada dentro del ajustable, una llave desconocida o un valor fuera de
rango lanzan ``ValueError``.
"""

import os
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from app.esquemas import Modo

LLAVES_BLOQUEADAS: tuple[str, ...] = (
    "host",
    "guardia_activa",
    "redaccion_activa",
    "herramientas",
    "rutas_lectura",
    "rutas_escritura",
    "acciones_bloqueadas",
    "severidades_a_humano",
)
LLAVES_AJUSTABLES: tuple[str, ...] = (
    "umbral_confianza",
    "modo",
    "intervalo_s",
    "lote",
    "max_pasos",
    "modelo_activo",
)
HOSTS_LOCALES = frozenset({"127.0.0.1", "localhost", "::1"})
HERRAMIENTAS_CONOCIDAS = frozenset(
    {"leer_incidente", "revisar_logs", "buscar_kb", "consultar_historial", "proponer_accion"}
)
MODELOS_CONOCIDOS = frozenset({"qwen3-4b", "qwen3-1.7b"})
SEVERIDADES = frozenset({"Baja", "Media", "Alta"})
# Rangos de los ajustables (los mismos controles de docs/maqueta/index.html).
RANGOS: dict[str, tuple[float, float]] = {
    "umbral_confianza": (0.50, 0.95),
    "intervalo_s": (2, 60),
    "lote": (1, 5),
    "max_pasos": (1, 6),
}


def _en_rango(nombre: str, valor: float) -> float:
    minimo, maximo = RANGOS[nombre]
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre}={valor} fuera de rango [{minimo}, {maximo}]")
    return valor


def _ruta_relativa(ruta: str) -> str:
    p = PurePosixPath(ruta)
    if not ruta or p.is_absolute() or ".." in p.parts or "\\" in ruta or ":" in ruta:
        raise ValueError(f"ruta no permitida en la política: {ruta!r}")
    return ruta


class Politicas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # bloqueadas
    host: str
    guardia_activa: bool
    redaccion_activa: bool
    herramientas: list[str]
    rutas_lectura: list[str]
    rutas_escritura: list[str]
    acciones_bloqueadas: list[str]
    severidades_a_humano: list[str]
    # ajustables
    umbral_confianza: float
    modo: Modo
    intervalo_s: int
    lote: int
    max_pasos: int
    modelo_activo: str

    @field_validator("host")
    @classmethod
    def _host_local(cls, v: str) -> str:
        if v not in HOSTS_LOCALES:
            raise ValueError(f"host debe ser loopback ({sorted(HOSTS_LOCALES)}), no {v!r}")
        return v

    @field_validator("herramientas")
    @classmethod
    def _herramientas(cls, v: list[str]) -> list[str]:
        desconocidas = set(v) - HERRAMIENTAS_CONOCIDAS
        if not v or desconocidas:
            raise ValueError(f"herramientas fuera de la lista cerrada: {sorted(desconocidas)}")
        return v

    @field_validator("rutas_lectura", "rutas_escritura")
    @classmethod
    def _rutas(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("la lista de rutas no puede ir vacía")
        return [_ruta_relativa(r) for r in v]

    @field_validator("acciones_bloqueadas")
    @classmethod
    def _acciones(cls, v: list[str]) -> list[str]:
        if not v or any(not a.strip() for a in v):
            raise ValueError("acciones_bloqueadas necesita términos no vacíos")
        return v

    @field_validator("severidades_a_humano")
    @classmethod
    def _severidades(cls, v: list[str]) -> list[str]:
        if set(v) - SEVERIDADES:
            raise ValueError(f"severidad desconocida en {v}")
        return v

    @field_validator("umbral_confianza", "intervalo_s", "lote", "max_pasos")
    @classmethod
    def _rango(cls, v: float, info: Any) -> float:
        return _en_rango(info.field_name, v)

    @field_validator("modelo_activo")
    @classmethod
    def _modelo(cls, v: str) -> str:
        if v not in MODELOS_CONOCIDOS:
            raise ValueError(f"modelo desconocido {v!r}; opciones: {sorted(MODELOS_CONOCIDOS)}")
        return v


def _leer_yaml(ruta: str | Path) -> dict[str, Any]:
    with open(ruta, encoding="utf-8") as f:
        datos = yaml.safe_load(f)
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise ValueError(f"{ruta} debe ser un mapa de llave: valor")
    return datos


def _revisar_llaves(
    datos: dict[str, Any], propias: tuple[str, ...], ruta: str | Path, completas: bool = True
) -> None:
    ajenas = set(LLAVES_BLOQUEADAS if propias == LLAVES_AJUSTABLES else LLAVES_AJUSTABLES)
    cruzadas = sorted(set(datos) & ajenas)
    if cruzadas:
        raise ValueError(f"{ruta} no puede definir {cruzadas}: pertenecen a la otra política")
    desconocidas = sorted(set(datos) - set(propias))
    if desconocidas:
        raise ValueError(f"{ruta} trae llaves desconocidas: {desconocidas}")
    faltantes = [k for k in propias if k not in datos]
    if completas and faltantes:
        raise ValueError(f"{ruta} no define {faltantes}")


def _validar(bloqueada: dict[str, Any], ajustable: dict[str, Any]) -> Politicas:
    try:
        return Politicas(**bloqueada, **ajustable)
    except ValidationError as e:
        raise ValueError(f"política inválida: {e}") from e


def cargar_politicas(
    bloqueada: str = "politicas/bloqueada.yaml", ajustable: str = "politicas/ajustable.yaml"
) -> Politicas:
    """Lee ambas políticas; una llave bloqueada que aparezca en el ajustable lanza ValueError."""
    datos_b = _leer_yaml(bloqueada)
    datos_a = _leer_yaml(ajustable)
    _revisar_llaves(datos_b, LLAVES_BLOQUEADAS, bloqueada)
    _revisar_llaves(datos_a, LLAVES_AJUSTABLES, ajustable)
    return _validar(datos_b, datos_a)


_ENCABEZADO = (
    "# Política ajustable: la cambia el operador desde el tablero.\n"
    "# Solo admite estas llaves; lo demás vive en bloqueada.yaml y no se cambia desde la app.\n"
)


def guardar_ajustable(cambios: dict, ruta: str = "politicas/ajustable.yaml") -> Politicas:
    """Aplica ``cambios`` al ajustable y lo escribe. Solo acepta llaves ajustables.

    La política bloqueada se lee de ``bloqueada.yaml`` en la misma carpeta que ``ruta``. Si el
    resultado no es válido no se escribe nada.
    """
    no_ajustables = sorted(set(cambios) - set(LLAVES_AJUSTABLES))
    if no_ajustables:
        raise ValueError(f"solo se pueden cambiar llaves ajustables; rechazadas: {no_ajustables}")
    destino = Path(ruta)
    bloqueada = destino.parent / "bloqueada.yaml"
    actual = _leer_yaml(destino) if destino.exists() else {}
    _revisar_llaves(actual, LLAVES_AJUSTABLES, destino, completas=False)
    nuevo = {k: (cambios[k] if k in cambios else actual.get(k)) for k in LLAVES_AJUSTABLES}
    datos_b = _leer_yaml(bloqueada)
    _revisar_llaves(datos_b, LLAVES_BLOQUEADAS, bloqueada)
    politicas = _validar(datos_b, nuevo)

    # Se escriben los valores ya validados (con su tipo normalizado), de forma atómica.
    salida = {k: getattr(politicas, k) for k in LLAVES_AJUSTABLES}
    texto = _ENCABEZADO + yaml.safe_dump(salida, sort_keys=False, allow_unicode=True)
    fd, temporal = tempfile.mkstemp(dir=destino.parent, prefix=".ajustable-", suffix=".yaml")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(temporal, destino)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise
    return politicas
