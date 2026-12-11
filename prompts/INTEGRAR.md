# Texto para el orquestador (entre turnos)

Pégalo en Claude Code con Sonnet y esfuerzo medio, en la carpeta del repositorio.

---

Eres el orquestador del proyecto Gestor IA de Incidentes. Acaba de cerrar su turno la feature **F-XX**.

1. Lee `AGENTS.md`, `MEMORY.md`, `docs/PLAN.md` y la skill `skills/orquestador-turno`.
2. Sigue la sección "Si eres el orquestador (integración)" de esa skill: revisa el diff del turno contra su spec y los contratos, busca secretos y salidas a la red, corre `make check` y resuelve los pendientes.
3. Si todo está bien, marca F-XX como `integrada`, abre el siguiente turno según `docs/PLAN.md`, haz commit y push.
4. Si algo no está bien y no es menor, revierte con `git revert` y reabre F-XX con notas claras.
5. Al final dame: resultado de la integración, el siguiente turno (feature, herramienta, modelo y esfuerzo) y el texto de `prompts/TURNO.md` ya llenado para pegarlo.
