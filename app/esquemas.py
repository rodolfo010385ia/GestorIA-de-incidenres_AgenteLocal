from datetime import datetime
from enum import StrEnum
from typing import Literal
from pydantic import BaseModel, Field

class Estado(StrEnum):
    NUEVO = "Nuevo"
    EN_ANALISIS = "En análisis"
    DIAGNOSTICADO = "Diagnosticado"
    REQUIERE_HUMANO = "Requiere humano"
    APROBADO = "Aprobado"
    CORREGIDO = "Corregido"
    RECHAZADO = "Rechazado"
    ATENDIDO = "Atendido"
    ERROR = "Error"

Severidad = Literal["Baja", "Media", "Alta"]
Modo = Literal["pasos", "intervalos", "piloto"]
Decision = Literal["Aprobado", "Corregido", "Rechazado"]

class App(BaseModel):
    id: str                       # "APP-07"
    nombre: str                   # "Portal RH"
    dueno: str
    stack: str
    criticidad: Severidad
    runbook: str | None = None    # "RB-PRH-03"

class Incidente(BaseModel):
    id: str                       # "INC-101"
    app_reportada: str            # nombre de app tal como lo escribió quien reporta
    titulo: str
    descripcion: str
    ruta_log: str                 # relativa a datos/logs/
    severidad_reportada: Severidad
    estado: Estado = Estado.NUEVO
    creado_en: datetime
    actualizado_en: datetime

class Dictamen(BaseModel):
    """Salida del agente. Los nombres de campo siguen el JSON del SDD."""
    incidente: str
    app: str
    severidad: Severidad
    causa: str                    # "no está en el log" si no hay evidencia
    linea_log: int | None = Field(default=None, ge=1)
    acciones: list[str] = Field(min_length=1, max_length=6)
    accion_bloqueada: bool = False
    confianza: float = Field(ge=0, le=1)

class ResultadoRevision(BaseModel):
    requiere_humano: bool
    motivo: str | None = None     # "confianza", "severidad", "accion_bloqueada", "json_invalido", "cita_invalida"

class Paso(BaseModel):
    ejecucion_id: int
    n: int                        # 1..max_pasos
    herramienta: str
    argumentos: dict
    resumen_resultado: str        # redactado, máximo 500 caracteres
    permitido: bool
    duracion_ms: int
    ts: datetime

class Ejecucion(BaseModel):
    id: int | None = None
    incidente_id: str
    modo: Modo
    modelo: str
    precision: str = "INT4"
    dispositivo: str = "CPU"
    inicio: datetime
    fin: datetime | None = None
    estado: Estado | None = None
    ttft_ms: int | None = None
    tokens_por_s: float | None = None
    tokens_generados: int = 0
    latencia_ms: int | None = None
    cpu_pct: float | None = None
    ram_mb: float | None = None
    json_valido: bool | None = None
