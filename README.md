# Gestor IA de Incidentes

Agente de IA **local** para el triage de incidentes de soporte de aplicaciones web. Lee el incidente y su log, confirma la app, cita la línea que explica la causa, propone pasos del runbook y deja cada caso listo para que una persona lo apruebe. Todo corre en la máquina: el modelo (Qwen3-4B INT4) se sirve con OpenVINO Model Server en `127.0.0.1`, el estado vive en SQLite y el tablero es Streamlit.

Proyecto de la Unidad 5 (Agentic AI) del programa Intel AI for Future Workforce. Todos los datos son sintéticos.

> Estado: en construcción. Este README se completa en la feature F-11 con la instalación paso a paso.

## Documentos

| Documento | Contenido |
| --- | --- |
| [`docs/SDD.md`](docs/SDD.md) | Especificación completa: requisitos, arquitectura, datos, agente, demo, evidencia, riesgos y trazabilidad con la rúbrica |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Resumen técnico y contratos entre módulos |
| [`docs/maqueta/index.html`](docs/maqueta/index.html) | Maqueta interactiva del tablero (ábrela en el navegador) |
| [`docs/PLAN.md`](docs/PLAN.md) | Reparto del trabajo entre agentes, turnos y compuertas |
| [`features/`](features/) | Una spec por feature, lista para pasar a un agente |
| [`AGENTS.md`](AGENTS.md) | Reglas para cualquier agente de código que trabaje aquí |
| [`MEMORY.md`](MEMORY.md) | Memoria compartida: turno actual, decisiones y bitácora |
| [`skills/`](skills/) | Skills compartidas por los agentes |

## Cómo se construye

El desarrollo se hace con varios agentes (Claude, ChatGPT/Codex y Gemini/Antigravity) **por turnos, en el mismo worktree y la rama `main`**. Un orquestador integra cada turno y abre el siguiente. Ver [`docs/PLAN.md`](docs/PLAN.md).

1. Revisa `MEMORY.md` > Turno actual.
2. Abre la herramienta del agente asignado en esta carpeta y pega el prompt de ese turno, que está en [`prompts/turnos/`](prompts/turnos/) (formato ROC: Rol, Objetivo, Contexto, con sus skills).
3. Al terminar, pega [`prompts/INTEGRAR.md`](prompts/INTEGRAR.md) en Claude Code para integrar y abrir el siguiente turno.

## Requisitos (previstos)

- macOS con Docker Desktop (8 GB asignados) o Linux.
- Python 3.12.
- Unos 10 GB libres para convertir el modelo.

## Lo que no se sube

Modelos, `.env`, `estado.db`, `logs/`, `salidas/` y llaves. Ver `.gitignore`.
