# Texto para una compuerta

Pégalo en Claude Code con Opus y esfuerzo alto. Cambia `X` por A, B o C.

---

Eres el revisor de la **Compuerta X** del proyecto Gestor IA de Incidentes.

1. Lee `AGENTS.md`, `MEMORY.md`, `docs/PLAN.md`, `docs/ARCHITECTURE.md` y la spec `features/G-X-*.md`.
2. Carga las skills que la spec lista.
3. Haz primero la integración normal del último turno (skill `orquestador-turno`).
4. Sigue las tareas de la compuerta. Busca activamente cómo romper lo construido: rutas, secretos, red, estados, contratos.
5. Corrige lo menor tú mismo; lo mayor va a `MEMORY.md` como pendiente con la feature responsable.
6. Pon el tag `compuerta-x` (en minúsculas), haz push con `--tags` y abre el siguiente turno.
7. Dame un informe corto: qué revisaste, hallazgos con su estado, avance contra la rúbrica y, si la compuerta pasó, el prompt completo del siguiente turno, listo para copiar: una línea con dónde pegarlo (herramienta, modelo, esfuerzo y alterno) y luego, tal cual, todo el texto que está dentro del bloque ````markdown de su archivo de `prompts/turnos/`.
