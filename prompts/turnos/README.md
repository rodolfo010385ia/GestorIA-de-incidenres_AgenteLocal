# Prompts por turno

Un prompt con formato ROC (Rol, Objetivo, Contexto) por turno, con sus skills. Abre el archivo del turno que indica `MEMORY.md` > Turno actual, copia el bloque y pégalo en la herramienta indicada.

| Turno | Prompt | Herramienta | Modelo | Esfuerzo | Skills |
| --- | --- | --- | --- | --- | --- |
| T01 | [F-00 Esqueleto y entorno](T01-F-00-esqueleto.md) | Codex (ChatGPT) | Tierra | medio | `orquestador-turno` |
| T02 | [F-01 Datos sintéticos](T02-F-01-datos-sinteticos.md) | Antigravity | Neon | medio | `evidencia-rubrica` |
| T03 | [F-02 Estado en SQLite](T03-F-02-estado-sqlite.md) | Claude Code | Sonnet | alto | `sqlite-estado` |
| T04 | [F-03 Modelo y OVMS](T04-F-03-modelo-ovms.md) | Codex (ChatGPT) | Sol | alto | `ovms-modelo` |
| T05 | [F-04 Seguridad local](T05-F-04-seguridad-local.md) | Claude Code | Opus | alto | `seguridad-local` |
| T06 | [F-05 Herramientas del agente](T06-F-05-herramientas.md) | Claude Code | Sonnet | medio | `herramienta-segura` |
| T07 | [G-A Compuerta A: base, seguridad y herramientas](T07-G-A-compuerta-a.md) | Claude Code | Opus | alto | `orquestador-turno`, `seguridad-local`, `evidencia-rubrica` |
| T08 | [F-06 Núcleo del agente](T08-F-06-agente.md) | Codex (ChatGPT) | Astra | alto | `herramienta-segura`, `ovms-modelo` |
| T09 | [F-07 Auditoría y métricas](T09-F-07-auditoria-metricas.md) | Antigravity | Hidrogen | medio | `evidencia-rubrica` |
| T10 | [G-B Compuerta B: primera corrida real](T10-G-B-compuerta-b.md) | Claude Code | Opus | alto | `orquestador-turno`, `ovms-modelo`, `evidencia-rubrica` |
| T11 | [F-08 Modos de ejecución](T11-F-08-modos.md) | Codex (ChatGPT) | Sol | medio | `sqlite-estado` |
| T12 | [F-09 Tablero Streamlit](T12-F-09-tablero.md) | Antigravity | Hidrogen | alto | `streamlit-tablero` |
| T13 | [F-10 Pruebas, benchmark y mitigación](T13-F-10-pruebas-bench.md) | Codex (ChatGPT) | Sol | alto | `evidencia-rubrica`, `seguridad-local` |
| T14 | [G-C Compuerta C: revisión contra la rúbrica](T14-G-C-compuerta-c.md) | Claude Code | Opus | alto | `orquestador-turno`, `evidencia-rubrica`, `seguridad-local` |
| T15 | [F-11 Entrega y soberanía](T15-F-11-entrega.md) | Antigravity | Neon | medio | `sbom-empaquetado` |
| T16 | [F-12 Guion del video y evidencias](T16-F-12-guion-video.md) | Antigravity | Carbon | medio | `evidencia-rubrica` |

Entre turnos, el orquestador usa `prompts/INTEGRAR.md` (Claude Code, Sonnet, medio). Las compuertas ya incluyen la integración.

Si cambias el agente de un turno en `docs/PLAN.md`, cambia también la tabla de su prompt y la línea `Agente:`.
