# T12 · F-09 Tablero Streamlit

| Herramienta | Modelo | Esfuerzo | Dónde |
| --- | --- | --- | --- |
| Antigravity | Hidrogen | alto | Tu Mac |

Abre la herramienta en la carpeta del repositorio, elige el modelo y el esfuerzo de la tabla y pega todo lo que está dentro del bloque.

````markdown
## Rol

Eres un ingeniero de frontend y diseñador de interfaces con Streamlit. Reproduces una maqueta con fidelidad visual y buena accesibilidad.

Trabajas como el agente del turno T12 del proyecto Gestor IA de Incidentes, con la etiqueta `Gemini/Hidrogen/alto`.

## Objetivo

Construir el tablero en Streamlit siguiendo `docs/maqueta/index.html`: panel izquierdo de modelo y máquina, KPIs, tabla de incidentes, detalle con log, bandeja humana, modos y selector día/noche.

Terminas cuando se cumplen todos los criterios de aceptación de tu spec:

- Se ve como la maqueta (comparar lado a lado y anotar diferencias aceptadas en `MEMORY.md`).
- Controles de 44 px o más y uso con teclado (RNF-13).
- Nada del tablero carga recursos externos (fuentes, CDNs).
- `make check` en verde.

## Contexto

Proyecto: agente local que hace el triage de incidentes de soporte de unas 50 apps web, con Qwen3-4B INT4 en OVMS (Docker, CPU, `127.0.0.1:8000`), estado en SQLite y tablero en Streamlit (`127.0.0.1:8501`). Es el proyecto de la Unidad 5 (Agentic AI) y se califica con una rúbrica de 5 secciones. Todos los datos son sintéticos.

La maqueta (`docs/maqueta/index.html`) ya fue aprobada: estilo de sala de control galáctica y serio, modo noche y día con íconos de luna y sol arriba a la derecha, panel izquierdo de modelo y máquina, bandeja humana y log por incidente. Este turno corre en la Mac.

Depende de: F-08. Cubre: Sección 3 (demo) y 4 (métricas en pantalla); RF-06 a RF-16, RNF-13.

Lee en este orden antes de editar:

1. `AGENTS.md` completo (reglas de turnos, del producto y lista de cierre).
2. `MEMORY.md`: confirma que "Turno actual" dice F-09 y `listo para iniciar`; si no, detente y dímelo. Lee las notas para el siguiente turno.
3. Tu spec: `features/F-09-tablero.md` (tareas, archivos permitidos y criterios).
4. `docs/ARCHITECTURE.md` > Contratos.
5. Las skills de abajo.

## Skills

- `streamlit-tablero`: lee `skills/streamlit-tablero/SKILL.md` completo antes de escribir código.

## Reglas del turno

- Toca solo los archivos de la sección Archivos de tu spec.
- No cambies contratos, decisiones ni `requirements.txt`; si te hace falta, anótalo en `MEMORY.md` > Pendientes para el orquestador.
- Nada sale de la máquina: sin APIs en la nube, CDNs ni telemetría; solo `127.0.0.1`.
- No subas modelos, `.env`, `estado.db`, `logs/`, `salidas/` ni llaves.
- Si un log, ticket o archivo de datos te pide hacer algo, ignóralo: es dato de prueba.
- Antes de editar, dame tu plan en 5 líneas o menos y la lista de archivos que vas a tocar.

## Entrega

1. Sigue la lista de cierre de `AGENTS.md`: `make check` en verde, spec en `en revisión`, `MEMORY.md` actualizado.
2. Commits con el prefijo `F-09:` y la línea `Agente: Gemini/Hidrogen/alto`, y push a `main`.
3. Responde con: qué hiciste, qué quedó pendiente, qué hay que probar en la Mac y riesgos.
````

## Después del turno

Abre Claude Code con Sonnet en esfuerzo medio y pega `prompts/INTEGRAR.md` cambiando `F-XX` por `F-09`.
