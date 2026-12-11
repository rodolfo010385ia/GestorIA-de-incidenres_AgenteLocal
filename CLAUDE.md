# CLAUDE.md

@AGENTS.md

## Notas para Claude Code

- Las skills del proyecto están en `skills/` y se exponen en `.claude/skills/` (enlace simbólico). Carga las que tu spec lista antes de escribir código.
- En turnos de esfuerzo alto, usa modo plan primero y muestra el plan antes de editar.
- Si usas subagentes, que solo lean o trabajen dentro de los archivos de tu spec.
- No escribas tu modelo ni versión en commits ni archivos; usa la etiqueta de `docs/PLAN.md` en la línea `Agente:`.
