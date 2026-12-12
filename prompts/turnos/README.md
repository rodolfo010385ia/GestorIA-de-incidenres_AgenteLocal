# Prompts por turno

Un prompt con formato ROC (Rol, Objetivo, Contexto) por turno, con sus skills. Abre el archivo del turno que indica `MEMORY.md` > Turno actual, copia el bloque y pégalo en la herramienta indicada.

| Turno | Prompt | Principal | Alterno | Skills |
| --- | --- | --- | --- | --- |
| T01 | [F-00 Esqueleto y entorno](T01-F-00-esqueleto.md) | Codex (ChatGPT) · Tierra · medio | Antigravity · Carbon · medio | `orquestador-turno` |
| T02 | [F-01 Datos sintéticos](T02-F-01-datos-sinteticos.md) | Antigravity · Neon · medio | Codex (ChatGPT) · Tierra · medio | `evidencia-rubrica` |
| T03 | [F-02 Estado en SQLite](T03-F-02-estado-sqlite.md) | Claude Code · Sonnet · alto | Codex (ChatGPT) · Sol · alto | `sqlite-estado` |
| T04 | [F-03 Modelo y OVMS](T04-F-03-modelo-ovms.md) | Codex (ChatGPT) · Sol · alto | Claude Code · Sonnet · alto | `ovms-modelo` |
| T05 | [F-04 Seguridad local](T05-F-04-seguridad-local.md) | Claude Code · Opus · alto | Codex (ChatGPT) · Astra · alto | `seguridad-local` |
| T06 | [F-05 Herramientas del agente](T06-F-05-herramientas.md) | Claude Code · Sonnet · medio | Codex (ChatGPT) · Sol · medio | `herramienta-segura` |
| T07 | [G-A Compuerta A: base, seguridad y herramientas](T07-G-A-compuerta-a.md) | Claude Code · Opus · alto | Codex (ChatGPT) · Astra · alto | `orquestador-turno`, `seguridad-local`, `evidencia-rubrica` |
| T08 | [F-06 Núcleo del agente](T08-F-06-agente.md) | Codex (ChatGPT) · Astra · alto | Claude Code · Opus · alto | `herramienta-segura`, `ovms-modelo` |
| T09 | [F-07 Auditoría y métricas](T09-F-07-auditoria-metricas.md) | Antigravity · Hidrogen · medio | Codex (ChatGPT) · Sol · medio | `evidencia-rubrica` |
| T10 | [G-B Compuerta B: primera corrida real](T10-G-B-compuerta-b.md) | Claude Code · Opus · alto | Antigravity · Hidrogen · alto | `orquestador-turno`, `ovms-modelo`, `evidencia-rubrica` |
| T11 | [F-08 Modos de ejecución](T11-F-08-modos.md) | Codex (ChatGPT) · Sol · medio | Claude Code · Sonnet · medio | `sqlite-estado` |
| T12 | [F-09 Tablero Streamlit](T12-F-09-tablero.md) | Antigravity · Hidrogen · alto | Claude Code · Sonnet · alto | `streamlit-tablero` |
| T13 | [F-10 Pruebas, benchmark y mitigación](T13-F-10-pruebas-bench.md) | Codex (ChatGPT) · Sol · alto | Antigravity · Hidrogen · alto | `evidencia-rubrica`, `seguridad-local` |
| T14 | [G-C Compuerta C: revisión contra la rúbrica](T14-G-C-compuerta-c.md) | Claude Code · Opus · alto | Codex (ChatGPT) · Astra · alto | `orquestador-turno`, `evidencia-rubrica`, `seguridad-local` |
| T15 | [F-11 Entrega y soberanía](T15-F-11-entrega.md) | Antigravity · Neon · medio | Codex (ChatGPT) · Tierra · medio | `sbom-empaquetado` |
| T16 | [F-12 Guion del video y evidencias](T16-F-12-guion-video.md) | Antigravity · Carbon · medio | Claude Code · Haiku · medio | `evidencia-rubrica` |
| T17 | [F-13 Ajuste del guion al desarrollo terminado](T17-F-13-ajuste-guion.md) | Claude Duet · canal `video-entregable-5` | Antigravity · Neon · medio | `evidencia-rubrica` |
| T18 | [F-14 Script de grabación y narración](T18-F-14-grabacion-narracion.md) | Codex (ChatGPT) · Sol · alto | Claude Code · Sonnet · alto | `evidencia-rubrica`, `ovms-modelo` |

El alterno es de otro proveedor, para que una sola suscripción agotada no detenga el turno. El mismo prompt sirve para los dos.

T17 es el único turno que no corre en una herramienta de código: se pega en el canal `video-entregable-5` de Claude Duet, donde está el guion de trabajo, y ese Claude lee y escribe el repositorio en GitHub.

Al cerrar, cada agente te entrega ya llenado el prompt del orquestador (o, antes de una compuerta, el siguiente turno). Cópialo tal cual. El orquestador y las compuertas, a su vez, te entregan el prompt completo del siguiente turno, así no tienes que abrir el archivo. Entre turnos, el orquestador usa ese prompt o, como respaldo, `prompts/INTEGRAR.md` con Claude Code, Sonnet, medio (alterno: Codex, Sol, medio). Las compuertas ya incluyen la integración.

Si cambias el agente o el alterno de un turno en `docs/PLAN.md`, cambia también la tabla de su prompt.
