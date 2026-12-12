# MEMORY.md · Memoria compartida del proyecto

Archivo vivo. Lo leen todos los agentes al empezar y lo actualizan al cerrar su turno. Escribe hechos cortos y con fecha. No pegues logs, secretos ni salidas largas.

## Turno actual

| Campo | Valor |
| --- | --- |
| Turno | T01 |
| Feature | F-00 Esqueleto y entorno |
| Agente | OpenAI/Tierra/medio (alterno: Gemini/Carbon/medio) |
| Estado | bloqueado |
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
| F-00 Esqueleto y entorno | OpenAI/Tierra/medio | bloqueada |
| F-01 Datos sintéticos | Gemini/Neon/medio | pendiente |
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

## Pendientes para el orquestador

- F-00: crear `requirements.txt` con las ocho dependencias y versiones fijadas de la spec; el prompt prohíbe a T01 modificarlo. Sin él no pasan `make setup` ni `make check`.
- F-00: `salidas/.gitkeep` está excluido por `.gitignore` y no puede incluirse sin cambiar la política de exclusión o forzar un archivo ignorado. Resolver si se requiere versionarlo.

## Notas para el siguiente turno

- Retomar F-00 tras resolver `requirements.txt`; instalar dependencias, ejecutar ruff y corregir formato, comprobar `make setup && make check` en carpeta limpia y completar el cierre.
- Pruebas parciales con Python 3.12, Pydantic y pytest de otro entorno local: 47 aprobadas. Una firma alterada en copia temporal hizo fallar `test_contratos.py`.

- F-00: crea el esqueleto con stubs que respeten exactamente los contratos de `docs/ARCHITECTURE.md`. Los stubs lanzan `NotImplementedError` y sus pruebas se marcan `xfail` hasta que llegue su feature.

## Por verificar en la Mac

Lo que un agente sin Docker o sin el modelo no pudo probar. Lo revisa el dueño del repositorio o F-03/F-10.

- F-00: ejecutar `make setup && make check` en una carpeta limpia una vez existan las dependencias fijadas.
- Comando exacto de OVMS 2026.5.0 y cifras reales de memoria (SDD, Arquitectura).
