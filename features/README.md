# Features

Cada archivo es una spec que se le pasa a un solo agente en su turno. El orden y el reparto están en `docs/PLAN.md`; el estado vivo, en `MEMORY.md`.

| Turno | Spec | Agente | Alterno | Depende de |
| --- | --- | --- | --- | --- |
| T01 | [F-00 Esqueleto y entorno](F-00-esqueleto.md) | OpenAI/Tierra/medio | Gemini/Carbon/medio | ninguna |
| T02 | [F-01 Datos sintéticos](F-01-datos-sinteticos.md) | Gemini/Neon/medio | OpenAI/Tierra/medio | F-00 |
| T03 | [F-02 Estado en SQLite](F-02-estado-sqlite.md) | Claude/Sonnet/alto | OpenAI/Sol/alto | F-00, F-01 |
| T04 | [F-03 Modelo y OVMS](F-03-modelo-ovms.md) | OpenAI/Sol/alto | Claude/Sonnet/alto | F-00 |
| T05 | [F-04 Seguridad local](F-04-seguridad-local.md) | Claude/Opus/alto | OpenAI/Astra/alto | F-00 |
| T06 | [F-05 Herramientas del agente](F-05-herramientas.md) | Claude/Sonnet/medio | OpenAI/Sol/medio | F-02, F-04 |
| T07 | [G-A Compuerta A: base, seguridad y herramientas](G-A-compuerta-a.md) | Claude/Opus/alto | OpenAI/Astra/alto | F-00 a F-05 |
| T08 | [F-06 Núcleo del agente](F-06-agente.md) | OpenAI/Astra/alto | Claude/Opus/alto | Compuerta A, F-03 |
| T09 | [F-07 Auditoría y métricas](F-07-auditoria-metricas.md) | Gemini/Hidrogen/medio | OpenAI/Sol/medio | F-06 |
| T10 | [G-B Compuerta B: primera corrida real](G-B-compuerta-b.md) | Claude/Opus/alto | Gemini/Hidrogen/alto | F-06, F-07 |
| T11 | [F-08 Modos de ejecución](F-08-modos.md) | OpenAI/Sol/medio | Claude/Sonnet/medio | Compuerta B |
| T12 | [F-09 Tablero Streamlit](F-09-tablero.md) | Gemini/Hidrogen/alto | Claude/Sonnet/alto | F-08 |
| T13 | [F-10 Pruebas, benchmark y mitigación](F-10-pruebas-bench.md) | OpenAI/Sol/alto | Gemini/Hidrogen/alto | F-09 |
| T14 | [G-C Compuerta C: revisión contra la rúbrica](G-C-compuerta-c.md) | Claude/Opus/alto | OpenAI/Astra/alto | F-10 |
| T15 | [F-11 Entrega y soberanía](F-11-entrega.md) | Gemini/Neon/medio | OpenAI/Tierra/medio | Compuerta C |
| T16 | [F-12 Guion del video y evidencias](F-12-guion-video.md) | Gemini/Carbon/medio | Claude/Haiku/medio | F-11 |
| T17 | [F-13 Ajuste del guion al desarrollo terminado](F-13-ajuste-guion.md) | Claude/Duet | Gemini/Neon/medio | F-12 |
| T18 | [F-14 Script de grabación y narración](F-14-grabacion-narracion.md) | OpenAI/Sol/alto | Claude/Sonnet/alto | F-13 |

## Formato de una spec

- **Tabla de cabecera:** turno, agente, dónde corre, dependencias, skills, puntos de la rúbrica y estado.
- **Objetivo:** qué queda hecho al final del turno.
- **Archivos:** los únicos que el agente puede tocar.
- **Tareas** y **Criterios de aceptación:** casillas que el agente marca al cerrar.

Estados: `pendiente`, `en curso`, `en revisión`, `integrada`, `bloqueada`. El agente pasa su spec a `en revisión`; solo el orquestador la pasa a `integrada`.
