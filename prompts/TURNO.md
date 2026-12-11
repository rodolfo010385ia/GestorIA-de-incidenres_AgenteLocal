# Texto genérico para iniciar un turno

Cada turno ya tiene su prompt ROC (Rol, Objetivo, Contexto) con sus skills en `prompts/turnos/`. Usa ese. Este texto genérico queda solo como respaldo, por ejemplo si agregas una feature nueva que aún no tiene prompt.

Pégalo en la herramienta del agente asignado (Claude Code, Codex o Antigravity), abierta en la carpeta del repositorio. Cambia `F-XX` por la feature del turno. El modelo y el esfuerzo están en `docs/PLAN.md`.

---

Eres el agente del turno de la feature **F-XX** del proyecto Gestor IA de Incidentes.

1. Lee `AGENTS.md` completo y síguelo.
2. Lee `MEMORY.md`. Confirma que "Turno actual" dice F-XX y `listo para iniciar`. Si no, detente y dime qué ves.
3. Lee tu spec en `features/F-XX-*.md`, la sección Contratos de `docs/ARCHITECTURE.md` y las skills que tu spec lista en `skills/`.
4. Antes de editar, dime en 5 líneas o menos tu plan y qué archivos vas a tocar.
5. Implementa solo lo de tu spec y solo en sus archivos. No cambies contratos; si te falta algo, anótalo en `MEMORY.md` > Pendientes para el orquestador.
6. Cierra con la lista de cierre de `AGENTS.md`: `make check` en verde, spec en `en revisión`, `MEMORY.md` actualizado, commits con tu etiqueta (`Agente: <Proveedor>/<Modelo>/<esfuerzo>`) y push.
7. Termina con un resumen: qué hiciste, qué quedó pendiente, qué se debe probar en la Mac y riesgos.
