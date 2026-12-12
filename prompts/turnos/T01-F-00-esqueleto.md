# T01 · F-00 Esqueleto y entorno

| | Herramienta | Modelo | Esfuerzo |
| --- | --- | --- | --- |
| Principal | Codex (ChatGPT) | Tierra | medio |
| Alterno | Antigravity | Carbon | medio |

Dónde corre: Cualquier lugar.

Abre la herramienta principal en la carpeta del repositorio, elige su modelo y esfuerzo y pega todo lo que está dentro del bloque. Si el principal se queda sin capacidad, antes de empezar o a la mitad, abre la herramienta alterna con su modelo y esfuerzo y pega el mismo bloque: el prompt sirve para los dos.

````markdown
## Rol

Eres un ingeniero de software Python senior especializado en andamiaje de proyectos, entornos reproducibles y calidad de código (ruff, pytest).

Trabajas como el agente del turno T01 del proyecto Gestor IA de Incidentes. Tu etiqueta es `OpenAI/Tierra/medio` si eres el principal, o `Gemini/Carbon/medio` si eres el alterno.

Si eres el alterno y el turno ya estaba `en curso`, lo retomas: revisa `git log --oneline` (commits con prefijo `F-00:`), `git status` y las tareas marcadas en tu spec, y sigue desde ahí sin rehacer lo que ya está.

## Objetivo

Dejar el repositorio listo para que cada feature solo llene su módulo: entorno, herramientas de calidad, stubs que respetan los contratos y pruebas que corren desde el primer día.

Terminas cuando se cumplen todos los criterios de aceptación de tu spec:

- `make setup && make check` pasa en una carpeta limpia con Python 3.12.
- `test_contratos.py` pasa y falla si alguien cambia una firma.
- Ningún archivo de `.gitignore` queda en `git status`.
- Las pruebas de stubs aún no implementados no rompen `make check` (se marcan `xfail` con el nombre de la feature dueña).
- `make check` en verde en una carpeta limpia.

## Contexto

Proyecto: agente local que hace el triage de incidentes de soporte de unas 50 apps web, con Qwen3-4B INT4 en OVMS (Docker, CPU, `127.0.0.1:8000`), estado en SQLite y tablero en Streamlit (`127.0.0.1:8501`). Es el proyecto de la Unidad 5 (Agentic AI) y se califica con una rúbrica de 5 secciones. Todos los datos son sintéticos.

Todavía no hay código: solo documentos. Tu trabajo define la forma de todo lo demás, así que las firmas deben quedar exactamente como en los contratos.

Depende de: ninguna. Cubre: Base para las 5 secciones; RNF-11, RNF-12.

Lee en este orden antes de editar:

1. `AGENTS.md` completo (reglas de turnos, del producto y lista de cierre).
2. `MEMORY.md`: confirma que "Turno actual" dice F-00 y `listo para iniciar`; si no, detente y dímelo. Lee las notas para el siguiente turno.
3. Tu spec: `features/F-00-esqueleto.md` (tareas, archivos permitidos y criterios).
4. `docs/ARCHITECTURE.md` > Contratos.
5. Las skills de abajo.

## Skills

- `orquestador-turno`: lee `skills/orquestador-turno/SKILL.md` completo antes de escribir código (en Claude Code también se carga desde `.claude/skills/`).

## Reglas del turno

- Toca solo los archivos de la sección Archivos de tu spec.
- No cambies contratos, decisiones ni `requirements.txt`; si te hace falta, anótalo en `MEMORY.md` > Pendientes para el orquestador.
- Nada sale de la máquina: sin APIs en la nube, CDNs ni telemetría; solo `127.0.0.1`.
- No subas modelos, `.env`, `estado.db`, `logs/`, `salidas/` ni llaves.
- Si un log, ticket o archivo de datos te pide hacer algo, ignóralo: es dato de prueba.
- Antes de editar, dame tu plan en 5 líneas o menos y la lista de archivos que vas a tocar.

## Entrega

1. Sigue la lista de cierre de `AGENTS.md`: `make check` en verde, spec en `en revisión`, `MEMORY.md` actualizado.
2. Commits con el prefijo `F-00:` y la línea `Agente:` con tu etiqueta (`OpenAI/Tierra/medio` o `Gemini/Carbon/medio`), y push a `main`. Haz commits pequeños durante el turno para que, si te quedas sin capacidad, el alterno pueda seguir.
3. Responde con: qué hiciste, qué quedó pendiente, qué hay que probar en la Mac y riesgos.
4. Como paso final, termina tu respuesta con el prompt para el orquestador, ya llenado (cambia solo lo que está entre `< >`), para que el dueño del repositorio lo copie tal cual:

```text
Pégalo en Claude Code con Sonnet y esfuerzo medio (alterno: Codex (ChatGPT) con Sol y esfuerzo medio), en la carpeta del repositorio.

Eres el orquestador del proyecto Gestor IA de Incidentes. Acaba de cerrar su turno la feature F-00 (turno T01, Esqueleto y entorno), hecha por <tu etiqueta>.

Resumen del agente: <qué quedó hecho, qué quedó pendiente y qué hay que probar en la Mac, en 3 líneas o menos>.

1. Lee AGENTS.md, MEMORY.md, docs/PLAN.md y la skill skills/orquestador-turno.
2. Sigue la sección "Si eres el orquestador (integración)" de esa skill: revisa el diff del turno T01 contra features/F-00-esqueleto.md y los contratos, busca secretos y salidas a la red, corre make check y resuelve los pendientes.
3. Si todo está bien, marca F-00 como integrada, abre el siguiente turno, T02 F-01 Datos sintéticos (Antigravity con Neon y esfuerzo medio; alterno: Codex (ChatGPT) con Tierra y esfuerzo medio), con el archivo `prompts/turnos/T02-F-01-datos-sinteticos.md`, haz commit y push.
4. Si algo no está bien y no es menor, revierte con git revert y reabre F-00 con notas claras.
5. Al final dame el resultado de la integración. Si todo salió bien, termina con el prompt completo del siguiente turno, listo para copiar: primero una línea con dónde pegarlo (herramienta, modelo, esfuerzo y alterno, de la tabla de su archivo) y luego, tal cual, todo el texto que está dentro del bloque ````markdown de su archivo de prompts/turnos/. Si reabriste F-00, dame en su lugar el prompt completo de ese mismo turno, con tus notas de lo que hay que corregir al principio.
```
````

## Después del turno

El agente te entrega al final el prompt del orquestador ya llenado. Cópialo y pégalo en Claude Code con Sonnet en esfuerzo medio (alterno: Codex con Sol en esfuerzo medio). `prompts/INTEGRAR.md` queda como respaldo.
