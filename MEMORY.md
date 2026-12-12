# MEMORY.md · Memoria compartida del proyecto

Archivo vivo. Lo leen todos los agentes al empezar y lo actualizan al cerrar su turno. Escribe hechos cortos y con fecha. No pegues logs, secretos ni salidas largas.

## Turno actual

| Campo | Valor |
| --- | --- |
| Turno | T03 |
| Feature | F-02 Estado en SQLite |
| Agente | Claude/Sonnet/alto (alterno: OpenAI/Sol/alto) |
| Estado | listo para iniciar |
| Rama | main |
| Último tag | ninguno |

Estados posibles: `listo para iniciar`, `en curso`, `esperando orquestador`, `bloqueado`.

## Decisiones vigentes

Solo el orquestador agrega o cambia decisiones. Si una feature necesita otra decisión, va a "Pendientes para el orquestador".

| # | Fecha | Decisión | Motivo |
| --- | --- | --- | --- |
| D-01 | 2026-12-11 | Modelo principal Qwen3-4B INT4 (sym, group size 128) en OVMS, en CPU | Cabe en 32 GB con margen; OVMS da API compatible con OpenAI y métricas |
| D-02 | 2026-12-11 | Modelo de comparación Qwen3-1.7B INT4 | Medir calidad contra latencia en la tabla de pruebas |
| D-03 | 2026-12-11 | Conversión y servicio en contenedores Linux (Docker) | OpenVINO 2026 no publica ruedas para Mac Intel |
| D-04 | 2026-12-11 | Estado en SQLite (modo WAL) con FTS5 para runbooks | Un solo archivo local, sin servidor |
| D-05 | 2026-12-11 | Tablero en Streamlit en 127.0.0.1:8501, siguiendo `docs/maqueta/index.html` | La maqueta ya fue aprobada |
| D-06 | 2026-12-11 | El agente solo propone; una persona aprueba | Requisito de la rúbrica y del SDD |
| D-07 | 2026-12-11 | Mitigación medida: redacción de secretos antes del modelo | Antes y después sobre los mismos casos (INC-111 como ejemplo) |
| D-08 | 2026-12-11 | Un solo worktree y una rama `main`, por turnos; tag por cada compuerta | Minimiza conflictos entre agentes de proveedores distintos |
| D-09 | 2026-12-11 | Umbral de confianza 0.70 para revisión humana | Ver SDD, reglas de revisión humana |
| D-10 | 2026-12-11 | Cada turno tiene un agente alterno de otro proveedor (ver `docs/PLAN.md`) | Seguir trabajando si un plan se queda sin capacidad |

## Estado de features

| Feature | Agente | Estado |
| --- | --- | --- |
| F-00 Esqueleto y entorno | OpenAI/Tierra/medio | integrada |
| F-01 Datos sintéticos | Gemini/Neon/medio | integrada |
| F-02 Estado en SQLite | Claude/Sonnet/alto | pendiente |
| F-03 Modelo y OVMS | OpenAI/Sol/alto | pendiente |
| F-04 Seguridad local | Claude/Opus/alto | pendiente |
| F-05 Herramientas del agente | Claude/Sonnet/medio | pendiente |
| Compuerta A | Claude/Opus/alto | pendiente |
| F-06 Núcleo del agente | OpenAI/Astra/alto | pendiente |
| F-07 Auditoría y métricas | Gemini/Hidrogen/medio | pendiente |
| Compuerta B | Claude/Opus/alto | pendiente |
| F-08 Modos de ejecución | OpenAI/Sol/medio | pendiente |
| F-09 Tablero Streamlit | Gemini/Hidrogen/alto | pendiente |
| F-10 Pruebas y benchmark | OpenAI/Sol/alto | pendiente |
| Compuerta C | Claude/Opus/alto | pendiente |
| F-11 Entrega y soberanía | Gemini/Neon/medio | pendiente |
| F-12 Guion del video y evidencias | Gemini/Carbon/medio | pendiente |
| F-13 Ajuste del guion al desarrollo terminado | Claude/Duet | pendiente |
| F-14 Script de grabación y narración | OpenAI/Sol/alto | pendiente |

Estados: `pendiente`, `en curso`, `en revisión`, `integrada`, `bloqueada`.

## Bitácora de turnos

| Turno | Fecha | Feature | Agente | Resultado | Commits |
| --- | --- | --- | --- | --- | --- |
| T00 | 2026-12-11 | Inicio del repositorio | Claude (preparación) | Archivos de agentes, arquitectura, specs, skills y plan | inicial |
| T01 | 2026-12-11 | F-00 Esqueleto y entorno | OpenAI/Tierra/medio | Bloqueado: falta requirements.txt; pruebas parciales aprobadas | ver git log |
| ORQ-01 | 2026-12-11 | Integración de F-00 | Claude/Sonnet/medio | Integrada: agregó `requirements.txt`, `pythonpath` y exclusión de `*.md` en ruff, formateó con ruff; `make check` en verde (47 pruebas) | ver git log |
| T02 | 2026-12-11 | F-01 Datos sintéticos | Gemini/Neon/medio | Completada y en revisión: 50 apps, 14 incidentes JSON, 14 logs (secretos inventados en 14/14, inyección en INC-107, Bearer en INC-111), 9 runbooks, 48 filas de historial, `esperados.csv`, `datos/README.md` y 7 pruebas en `pruebas/test_datos.py` (54 pruebas en verde) | ver git log |
| ORQ-02 | 2026-12-11 | Integración de F-01 | Claude/Sonnet/medio | Integrada: sin secretos reales, IPs públicas ni correos reales; cambió `logs/` por `/logs/` en `.gitignore`; `make check` en verde (54 pruebas) | ver git log |

## Pendientes para el orquestador

- Ninguno abierto. Resueltos en ORQ-02: `.gitignore` usa `/logs/`, así `datos/logs/` se versiona sin `-f`. Resueltos en ORQ-01: `requirements.txt` creado con versiones fijas; `salidas/.gitkeep` no se versiona (la carpeta está ignorada y el código la crea al escribir).

## Notas para el siguiente turno

- F-02 implementa `app/db.py`, incluida `cargar_semilla` desde `datos/` (ver `datos/README.md`).
- `datos/apps.csv`: `id,nombre,dueno,stack,criticidad,runbook` (50 filas; solo 9 con runbook, las otras 41 vacío).
- `datos/incidentes/INC-1xx.json` coinciden con `app.esquemas.Incidente` (estado `Nuevo`); `ruta_log` es relativa a `datos/logs/`.
- `datos/runbooks/RB-*.md` (9) van a `runbooks_fts`; `datos/historial.csv` tiene 48 filas (`incidente_id,app,resumen,solucion,fecha`).
- Los logs tienen secretos inventados a propósito (INC-111 con Bearer, INC-107 con inyección): no los "limpies"; `make check` está en 54 pruebas.

## Por verificar en la Mac

Lo que un agente sin Docker o sin el modelo no pudo probar. Lo revisa el dueño del repositorio o F-03/F-10.

- F-00: `make setup && make check` verificado por el orquestador en la Mac (Python 3.12, 47 pruebas); falta repetirlo en una carpeta recién clonada.
- Comando exacto de OVMS 2026.5.0 y cifras reales de memoria (SDD, Arquitectura).
