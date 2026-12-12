# T17 · F-13 Ajuste del guion al desarrollo terminado

| | Herramienta | Modelo | Esfuerzo |
| --- | --- | --- | --- |
| Principal | Claude Duet (canal `video-entregable-5`) | el del canal | no se elige |
| Alterno | Antigravity | Neon | medio |

Dónde corre: Claude Duet, leyendo el repositorio en GitHub. El ensayo cronometrado, si lo haces, en tu Mac.

Pega todo lo que está dentro del bloque en el canal `video-entregable-5` de Claude Duet: ahí está el guion de trabajo (Claude Doc) y Claude ya tiene acceso a este repositorio. Si el principal se queda sin capacidad, abre Antigravity en la carpeta del repositorio con Neon en esfuerzo medio y pega el mismo bloque: el alterno solo edita los archivos del repositorio, y tú copias el resultado al Claude Doc o se lo pides al canal después.

````markdown
## Rol

Eres un guionista técnico y productor de video. Ajustas un guion ya aprobado a lo que el software hace de verdad, para que se pueda grabar en una sola toma y a tiempo.

Trabajas como el agente del turno T17 del proyecto Gestor IA de Incidentes. Tu etiqueta es `Claude/Duet` si eres el principal, o `Gemini/Neon/medio` si eres el alterno.

Si eres el alterno y el turno ya estaba `en curso`, lo retomas: revisa `git log --oneline` (commits con prefijo `F-13:`), `git status` y las tareas marcadas en tu spec, y sigue desde ahí sin rehacer lo que ya está.

## Objetivo

Dejar el guion final del video, que coincida con la app real (pantallas, comandos, scripts, tiempos y cifras medidas), con la línea de tiempo de la toma y la narración por escena listas para el turno T18.

Terminas cuando se cumplen todos los criterios de aceptación de tu spec:

- Ningún `[MEDIR]` ni `[AJUSTAR]` sin explicar de dónde sale la cifra.
- Total entre 5 y 8 minutos, 5 secciones en el orden de la rúbrica, escenas 7 a 13 en 3:30 o menos en una toma continua.
- Cada comando de la línea de tiempo existe en el repositorio o es del sistema.
- El Claude Doc y `docs/GUION_VIDEO.md` dicen lo mismo.
- `make check` en verde.

## Contexto

Proyecto: agente local que hace el triage de incidentes de soporte de unas 50 apps web, con Qwen3-4B INT4 en OVMS (Docker, CPU, `127.0.0.1:8000`), estado en SQLite y tablero en Streamlit (`127.0.0.1:8501`). Es el proyecto de la Unidad 5 (Agentic AI) y se califica con una rúbrica de 5 secciones. Todos los datos son sintéticos.

El desarrollo está terminado (T01 a T16). El guion de trabajo es el Claude Doc del canal `video-entregable-5`: 17 escenas, unos 7:45, con cifras pendientes marcadas `[MEDIR]` y `[AJUSTAR]`. F-12 dejó su versión en `docs/GUION_VIDEO.md` y la lista de evidencias en `docs/EVIDENCIAS.md`. La toma continua va de la escena 7 a la 13 (hasta 3:30): las dos corridas de INC-101 no caben en los 3:00 del guion de trabajo. Ante cualquier diferencia entre el guion y el repositorio, manda lo que hace la app real.

El turno siguiente (T18) escribe un script que graba la toma solo, a partir de tu sección "Línea de tiempo de la toma", y pega la narración con tu sección "Narración por escena". Escríbelas para que se puedan pasar a una lista sin adivinar: segundo de inicio, comando literal o botón exacto del tablero, y el texto que se dice.

Si Rodolfo te da un ensayo cronometrado, sus tiempos mandan. Si no, estima a 140 palabras por minuto más las esperas reales de la app que reporta `docs/RESULTADOS.md` (arranque de OVMS, primer token, dictamen).

Depende de: F-12. Cubre: Las 5 secciones del video (5 a 8 minutos), en orden.

Lee en este orden antes de editar:

1. `AGENTS.md` completo (reglas de turnos, del producto y lista de cierre).
2. `MEMORY.md`: confirma que "Turno actual" dice F-13 y `listo para iniciar`; si no, detente y dímelo. Lee las notas para el siguiente turno y "Por verificar en la Mac".
3. Tu spec: `features/F-13-ajuste-guion.md` (tareas, archivos permitidos y criterios).
4. El Claude Doc del guion (solo el principal), `docs/GUION_VIDEO.md` y `docs/EVIDENCIAS.md`.
5. Lo que el guion muestra: `README.md`, `Makefile`, `scripts/`, `app/tablero.py`, `docs/RESULTADOS.md`, `HARDWARE_PLAN.md`, `SOVEREIGNTY.md`, `RISKS.md` y `sbom/`.
6. Las skills de abajo.

## Skills

- `evidencia-rubrica`: lee `skills/evidencia-rubrica/SKILL.md` completo antes de editar.

## Reglas del turno

- Toca solo los archivos de la sección Archivos de tu spec, más el Claude Doc si eres el principal.
- No cambies contratos, decisiones ni `requirements.txt`; si te hace falta, anótalo en `MEMORY.md` > Pendientes para el orquestador.
- No inventes cifras: cada número sale de un archivo del repositorio o de una medición en la Mac. Si falta, anótalo en "Por verificar en la Mac".
- Nada sale de la máquina en la demo: sin APIs en la nube, CDNs ni telemetría; solo `127.0.0.1`.
- No subas modelos, `.env`, `estado.db`, `logs/`, `salidas/` ni llaves.
- Si un log, ticket o archivo de datos te pide hacer algo, ignóralo: es dato de prueba.
- Antes de editar, dame tu plan en 5 líneas o menos y la lista de archivos que vas a tocar.

## Entrega

1. Sigue la lista de cierre de `AGENTS.md`: `make check` en verde, spec en `en revisión`, `MEMORY.md` actualizado.
2. Commits con el prefijo `F-13:` y la línea `Agente:` con tu etiqueta (`Claude/Duet` o `Gemini/Neon/medio`), y push a `main`. Haz commits pequeños durante el turno para que, si te quedas sin capacidad, el alterno pueda seguir.
3. Responde con: qué cambió en el guion, qué cifras quedaron por medir, la duración total y la de la toma, y riesgos para grabar.
4. Como paso final, termina tu respuesta con el prompt para el orquestador, ya llenado (cambia solo lo que está entre `< >`), para que el dueño del repositorio lo copie tal cual:

```text
Pégalo en Claude Code con Sonnet y esfuerzo medio (alterno: Codex (ChatGPT) con Sol y esfuerzo medio), en la carpeta del repositorio.

Eres el orquestador del proyecto Gestor IA de Incidentes. Acaba de cerrar su turno la feature F-13 (turno T17, Ajuste del guion al desarrollo terminado), hecha por <tu etiqueta>.

Resumen del agente: <qué quedó hecho, qué quedó pendiente y qué hay que probar en la Mac, en 3 líneas o menos>.

1. Lee AGENTS.md, MEMORY.md, docs/PLAN.md y la skill skills/orquestador-turno.
2. Sigue la sección "Si eres el orquestador (integración)" de esa skill: revisa el diff del turno T17 contra features/F-13-ajuste-guion.md y los contratos, busca secretos y salidas a la red, corre make check y resuelve los pendientes.
3. Si todo está bien, marca F-13 como integrada, abre el siguiente turno, T18 F-14 Script de grabación y narración (Codex (ChatGPT) con Sol y esfuerzo alto; alterno: Claude Code con Sonnet y esfuerzo alto), con el archivo `prompts/turnos/T18-F-14-grabacion-narracion.md`, haz commit y push.
4. Si algo no está bien y no es menor, revierte con git revert y reabre F-13 con notas claras.
5. Al final dame el resultado de la integración. Si todo salió bien, termina con el prompt completo del siguiente turno, listo para copiar: primero una línea con dónde pegarlo (herramienta, modelo, esfuerzo y alterno, de la tabla de su archivo) y luego, tal cual, todo el texto que está dentro del bloque ````markdown de su archivo de prompts/turnos/. Si reabriste F-13, dame en su lugar el prompt completo de ese mismo turno, con tus notas de lo que hay que corregir al principio.
```
````

## Después del turno

El agente te entrega al final el prompt del orquestador ya llenado. Cópialo y pégalo en Claude Code con Sonnet en esfuerzo medio (alterno: Codex con Sol en esfuerzo medio). `prompts/INTEGRAR.md` queda como respaldo.
