# Arquitectura · Gestor IA de Incidentes

Resumen técnico para los agentes de código. La versión completa, con requisitos y trazabilidad a la rúbrica, está en `docs/SDD.md`. La interfaz de referencia es `docs/maqueta/index.html`.

## Vista general

```mermaid
flowchart LR
  U[Operador] -->|127.0.0.1:8501| T[Tablero Streamlit]
  T --> A[Agente<br/>app/agente.py]
  A --> H[Herramientas<br/>app/herramientas.py]
  H --> D[(datos/<br/>logs, runbooks, historial)]
  H --> R[Redacción<br/>app/redaccion.py]
  A -->|OpenAI API<br/>127.0.0.1:8000/v3| O[OVMS en Docker<br/>Qwen3-4B INT4, CPU]
  A --> S[(estado.db<br/>SQLite WAL + FTS5)]
  A --> L[logs/audit.jsonl]
  A --> P[Políticas<br/>bloqueada.yaml + ajustable.yaml]
  T --> S
  T --> M[Métricas<br/>psutil + docker stats]
```

Recorrido de una solicitud (lo que se narra en el video, con INC-101):

1. El operador presiona Siguiente (modo por pasos), o el modo por intervalos o piloto toma el siguiente incidente `Nuevo`.
2. `agente.run_incidente` lo pasa a `En análisis` y abre una fila en `ejecuciones`.
3. El agente llama `leer_incidente` y `revisar_logs`; el texto del log pasa por la redacción de secretos.
4. Según lo que lee, llama `buscar_kb` y, si hace falta, `consultar_historial`.
5. Cada llamada al modelo va a OVMS por `127.0.0.1:8000`; máximo 6 pasos, temperatura 0, contexto de 4,096 tokens.
6. Cierra con `proponer_accion`; Pydantic valida el dictamen (un reintento si falla) y las reglas de revisión humana deciden `Diagnosticado` o `Requiere humano`. Todo queda en SQLite y en `logs/audit.jsonl`.
7. El tablero muestra el caso en la bandeja con su log, herramientas, confianza, latencia y uso de CPU y RAM; la persona aprueba, corrige o rechaza.

## Pila

La tabla completa, con el porqué de cada pieza, está en `docs/SDD.md` > Arquitectura.

| Pieza | Elección |
| --- | --- |
| Lenguaje | Python 3.12 en `.venv`, versiones fijadas en `requirements.txt` |
| Modelo | Qwen3-4B INT4 simétrico, group size 128 (NNCF); comparación con Qwen3-1.7B INT4; razonamiento de Qwen3 desactivado |
| Conversión | `optimum-cli export openvino` dentro de `python:3.13-slim` (salida en `modelos/`, fuera de git) |
| Servicio | OVMS 2026.5.0 en Docker, CPU, `-p 127.0.0.1:8000:8000`, `--tool_parser hermes3` |
| Cliente | SDK `openai` con `base_url=http://127.0.0.1:8000/v3` |
| Estado | `sqlite3` en modo WAL, FTS5 para runbooks, archivo `estado.db` |
| Validación | Pydantic 2 |
| Tablero | Streamlit en `127.0.0.1:8501`, `st.fragment(run_every=N)`, telemetría apagada |
| Métricas | psutil, `docker stats` y métricas de OVMS |
| Políticas | PyYAML |
| Auditoría | `logging` con formato JSON hacia `logs/audit.jsonl` |
| Pruebas | pytest y ruff (`make check`) |
| SBOM | cyclonedx-py (Python) y syft (imagen de OVMS) |
| Opcional | llama.cpp con Vulkan en la Radeon 5500M, solo para comparar |

## Estructura del repositorio

Sigue la del SDD. Entre paréntesis, la feature dueña de cada archivo.

```text
README.md  env_example  requirements.txt  pyproject.toml  Makefile  .gitignore   (F-00, F-11)
HARDWARE_PLAN.md (F-03)   SOVEREIGNTY.md  RISKS.md (F-11)
AGENTS.md  CLAUDE.md  GEMINI.md  MEMORY.md   (orquestador)
politicas/  bloqueada.yaml  ajustable.yaml   (F-04)
datos/      apps.csv  incidentes/  logs/  runbooks/  historial.csv  esperados.csv  (F-01)
app/
  __init__.py  config.py      (F-00)
  esquemas.py                 (F-00 crea; solo el orquestador cambia)
  db.py  esquema.sql          (F-02)
  redaccion.py  guardia_red.py  politicas.py   (F-04)
  herramientas.py             (F-05)
  llm.py                      (F-03)
  agente.py  prompts/sistema.md   (F-06)
  auditoria.py  metricas.py   (F-07)
  modos.py                    (F-08)
  tablero.py  estilo.css      (F-09)
scripts/
  perfil_maquina.sh  convertir_modelo.sh  iniciar_ovms.sh   (F-03)
  iniciar_tablero.sh          (F-09)
  bench.py  prueba_salida.py  contar_secretos.py   (F-10)
  empaquetar.sh               (F-11)
pruebas/    conftest.py  dobles.py (F-00)  test_<modulo>.py (cada feature)  test_casos.py (F-10)
sbom/       (F-11)
docs/       SDD.md  ARCHITECTURE.md  PLAN.md  maqueta/  RESULTADOS.md (F-10)  GUION_VIDEO.md  EVIDENCIAS.md (F-12, final en F-13)
video/      acciones.yaml  grabar.py  montar.py  README.md  requirements-video.txt  (F-14; salida/ y narracion/ fuera de git)
features/   specs por feature
skills/     skills compartidas (.claude/skills apunta aquí)
(fuera de git: modelos/  estado.db  logs/  salidas/  .env  dist/)
```

## Contratos

Estas firmas son el acuerdo entre features. Solo el orquestador las cambia. F-00 las crea como stubs que lanzan `NotImplementedError`.

### `app/esquemas.py`

```python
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
```

### `app/db.py` (F-02)

Tablas: `apps`, `incidentes`, `ejecuciones`, `pasos`, `dictamenes`, `revisiones`, `historial` y la tabla virtual `runbooks_fts`, con los campos del SDD > Modelo de datos.

```python
class TransicionInvalida(Exception): ...

def conectar(ruta: str = "estado.db") -> sqlite3.Connection: ...   # WAL, foreign_keys=ON, row_factory
def crear_esquema(con) -> None: ...
def cargar_semilla(con, carpeta_datos: str = "datos") -> dict[str, int]: ...  # filas por tabla
def obtener_app(con, nombre_o_id: str) -> App | None: ...
def obtener_incidente(con, incidente_id: str) -> Incidente: ...   # KeyError si no existe
def listar_incidentes(con, estado: Estado | None = None) -> list[Incidente]: ...
def siguiente_nuevo(con) -> Incidente | None: ...
def cambiar_estado(con, incidente_id: str, nuevo: Estado, actor: str, nota: str = "") -> None: ...
def recuperar_en_analisis(con) -> int: ...   # RF-17: En análisis -> Nuevo al reiniciar
def abrir_ejecucion(con, ej: Ejecucion) -> int: ...
def cerrar_ejecucion(con, ejecucion_id: int, **campos) -> None: ...
def registrar_paso(con, paso: Paso) -> None: ...
def guardar_dictamen(con, ejecucion_id: int, d: Dictamen, r: ResultadoRevision) -> int: ...
def ultimo_dictamen(con, incidente_id: str) -> tuple[Dictamen, ResultadoRevision] | None: ...
def pasos_de(con, incidente_id: str) -> list[Paso]: ...
def buscar_runbooks(con, consulta: str, limite: int = 3) -> list[dict]: ...
def historial_app(con, app: str, limite: int = 5) -> list[dict]: ...
def registrar_revision(con, dictamen_id: int, revisor: str, decision: Decision, comentario: str = "") -> None: ...
def kpis(con) -> dict: ...   # conteos por estado y en bandeja humana
```

Transiciones permitidas (cualquier otra lanza `TransicionInvalida`):

| Desde | Hacia |
| --- | --- |
| Nuevo | En análisis |
| En análisis | Diagnosticado, Requiere humano, Error, Nuevo (solo `recuperar_en_analisis`) |
| Diagnosticado, Requiere humano | Aprobado, Corregido, Rechazado |
| Aprobado, Corregido | Atendido |
| Error | Nuevo (reintento) |

Cada transición va en una transacción y llama a `auditoria.registrar("transicion", ...)`.

### `app/redaccion.py`, `app/guardia_red.py`, `app/politicas.py` (F-04)

```python
def redactar(texto: str) -> tuple[str, dict[str, int]]:
    """Reemplaza correos, IPs, Bearer, llaves de API y cadenas de conexión por [REDACTADO:<tipo>].
    Devuelve el texto y el conteo por tipo."""

class SalidaBloqueada(Exception): ...
def activar_guardia(permitidos: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")) -> None: ...
def desactivar_guardia() -> None: ...   # solo para pruebas

class Politicas(BaseModel):
    # bloqueadas
    host: str                         # "127.0.0.1"
    guardia_activa: bool              # True
    redaccion_activa: bool            # True
    herramientas: list[str]
    rutas_lectura: list[str]          # ["datos/"]
    rutas_escritura: list[str]        # ["salidas/"]
    acciones_bloqueadas: list[str]
    severidades_a_humano: list[str]   # ["Alta"]
    # ajustables
    umbral_confianza: float           # 0.70, rango 0.50-0.95
    modo: Modo                        # "pasos"
    intervalo_s: int                  # N
    lote: int                         # K
    max_pasos: int                    # 6
    modelo_activo: str                # "qwen3-4b"

def cargar_politicas(bloqueada: str = "politicas/bloqueada.yaml",
                     ajustable: str = "politicas/ajustable.yaml") -> Politicas: ...
    # una llave bloqueada que aparezca en ajustable lanza ValueError
def guardar_ajustable(cambios: dict, ruta: str = "politicas/ajustable.yaml") -> Politicas: ...
```

### `app/herramientas.py` (F-05)

Cada herramienta valida su entrada con un modelo Pydantic, redacta su salida y devuelve un `dict` serializable. Ninguna lee fuera de `datos/` ni escribe fuera de SQLite y `salidas/`; `salidas/INC-xxx.json` lo escribe el tablero al aprobar (RF-15).

```python
def leer_incidente(con, incidente_id: str) -> dict
def revisar_logs(con, incidente_id: str, desde: int = 1, max_lineas: int = 400,
                 redactar_texto: bool = True) -> dict
    # {"archivo", "lineas": [{"n": 42, "texto": "..."}], "redacciones": {...}}
def buscar_kb(con, consulta: str, limite: int = 3) -> dict
def consultar_historial(con, app: str, limite: int = 5) -> dict
def proponer_accion(con, ejecucion_id: int, dictamen: dict, acciones_bloqueadas: list[str]) -> dict
    # valida Dictamen; marca accion_bloqueada si coincide; devuelve el dictamen normalizado.
    # No guarda ni ejecuta: el agente lo guarda después de revisar().

ESQUEMAS: list[dict]          # formato "tools" de la API de OpenAI, uno por herramienta
def ejecutar(con, ejecucion_id: int, nombre: str, argumentos: dict, politicas: Politicas) -> tuple[dict, Paso]
    # despacho con lista cerrada; herramienta desconocida -> permitido=False
    # pasa politicas.redaccion_activa a revisar_logs y politicas.acciones_bloqueadas a proponer_accion
```

### `app/llm.py` (F-03)

```python
class ClienteLLM:
    def __init__(self, url: str = "http://127.0.0.1:8000/v3", modelo: str = "qwen3-4b",
                 timeout_s: int = 120): ...
    def chat(self, mensajes: list[dict], herramientas: list[dict] | None = None,
             temperatura: float = 0.0, max_tokens: int = 1024) -> dict: ...
        # {"mensaje": {...}, "tool_calls": [...], "ttft_ms", "tokens_generados", "tokens_por_s", "latencia_ms"}
    def salud(self) -> bool: ...
```

`pruebas/dobles.py` (F-00) trae `ClienteFalso`, con la misma interfaz y respuestas programadas, para probar sin OVMS.

### `app/agente.py` (F-06)

```python
def run_incidente(con, incidente_id: str, cliente: ClienteLLM, politicas: Politicas,
                  modo: Modo = "pasos") -> tuple[Dictamen | None, ResultadoRevision]: ...
def revisar(d: Dictamen | None, inc: Incidente, politicas: Politicas,
            lineas_log: set[int]) -> ResultadoRevision: ...
```

Reglas de `revisar` (cualquiera manda a `Requiere humano`): `d` es `None` (JSON inválido tras un reintento), `confianza < umbral_confianza`, `severidad` en `severidades_a_humano`, `accion_bloqueada`, o `linea_log` que no está en `lineas_log`.

### `app/auditoria.py` y `app/metricas.py` (F-07)

```python
def registrar(evento: str, **datos) -> None
    # una línea JSON en logs/audit.jsonl: ts, evento, incidente_id, ejecucion_id, modelo, datos (redactados)
def leer(evento: str | None = None, limite: int = 200) -> list[dict]

def instantanea() -> dict
    # {"cpu_pct", "ram_usada_gb", "ram_total_gb", "ovms": {"cpu_pct", "ram_mb"} | None,
    #  "gpu": "no usada", "npu": "no disponible", "modelo", "precision", "dispositivo"}
def resumen_latencias(con, ultimos: int = 50) -> dict   # p50, p95, ttft_p50, tokens_por_s
def perfil_maquina() -> dict                            # lee la salida de scripts/perfil_maquina.sh
```

### `app/modos.py` (F-08)

```python
def un_paso(con, cliente, politicas) -> str | None              # procesa el siguiente Nuevo (modo pasos)
def un_intervalo(con, cliente, politicas) -> list[str]          # procesa hasta `lote` (modo intervalos)
def piloto(con, cliente, politicas, detener: threading.Event) -> list[str]  # hasta vaciar o pausar
```

## Memoria estimada

| Pieza | RAM aproximada |
| --- | --- |
| Pesos Qwen3-4B INT4 | 2.3 a 2.6 GB |
| Caché KV (4k contexto) y OVMS | 1.0 a 1.5 GB |
| Python, Streamlit, SQLite | 0.4 a 0.6 GB |
| Total | cerca de 4.5 GB de 32 GB |

Las cifras se confirman en la Mac con `du -sh` y `docker stats` (ver `MEMORY.md` > Por verificar). Si no cupiera, la opción es el mismo OVMS en un servidor interno o una VM con CPU Xeon; la arquitectura pasaría a híbrida.

## Seguridad y localidad

- `guardia_red.activar_guardia()` se llama al arrancar la app (`app/__init__.py` lo hace siempre, sin depender de las políticas) y en `pruebas/conftest.py`.
- OVMS se publica con `-p 127.0.0.1:8000:8000`; el tablero con `--server.address 127.0.0.1` y `--browser.gatherUsageStats false`.
- `scripts/prueba_salida.py` demuestra que una conexión a un host externo se bloquea y queda en la auditoría.
- La evidencia de red restringida se toma repitiendo INC-101 con el Wi-Fi apagado (SDD > Evidencia).
- `politicas/bloqueada.yaml` fija host, guardia, redacción, herramientas, rutas, acciones bloqueadas y reglas de revisión humana; la app no puede cambiarlo.
