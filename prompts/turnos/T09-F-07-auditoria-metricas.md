# T09 · F-07 Auditoría y métricas

| | Herramienta | Modelo | Esfuerzo |
| --- | --- | --- | --- |
| Principal | Antigravity | Hidrogen | medio |
| Alterno | Codex (ChatGPT) | Sol | medio |

Dónde corre: Cualquier lugar.

Abre la herramienta principal en la carpeta del repositorio, elige su modelo y esfuerzo y pega todo lo que está dentro del bloque. Si el principal se queda sin capacidad, antes de empezar o a la mitad, abre la herramienta alterna con su modelo y esfuerzo y pega el mismo bloque: el prompt sirve para los dos.

````markdown
## Rol

Eres un ingeniero de observabilidad: logs estructurados en JSON, métricas de sistema y de latencia de inferencia.

Trabajas como el agente del turno T09 del proyecto Gestor IA de Incidentes. Tu etiqueta es `Gemini/Hidrogen/medio` si eres el principal, o `OpenAI/Sol/medio` si eres el alterno.

Si eres el alterno y el turno ya estaba `en curso`, lo retomas: revisa `git log --oneline` (commits con prefijo `F-07:`), `git status` y las tareas marcadas en tu spec, y sigue desde ahí sin rehacer lo que ya está.

## Objetivo

Implementar el log de auditoría en JSON y las métricas de máquina y latencia que alimentan el panel izquierdo y los KPIs.

Terminas cuando se cumplen todos los criterios de aceptación de tu spec:

- Una corrida de INC-101 deja líneas `transicion`, `herramienta` y `dictamen` en `logs/audit.jsonl`, sin secretos.
- `instantanea()` responde en menos de 1.5 s.
- Las pruebas no requieren Docker (usan un doble del comando).
- `make check` en verde.

## Contexto

Proyecto: agente local que hace el triage de incidentes de soporte de unas 50 apps web, con Qwen3-4B INT4 en OVMS (Docker, CPU, `127.0.0.1:8000`), estado en SQLite y tablero en Streamlit (`127.0.0.1:8501`). Es el proyecto de la Unidad 5 (Agentic AI) y se califica con una rúbrica de 5 secciones. Todos los datos son sintéticos.

El tablero mostrará estas métricas cada segundo, así que `instantanea()` debe ser rápida. La auditoría se muestra en el video como evidencia.

Depende de: F-06. Cubre: Sección 3 (dispositivo y latencia) y 4 (log JSON); RF-12, RF-13, RNF-08.

Lee en este orden antes de editar:

1. `AGENTS.md` completo (reglas de turnos, del producto y lista de cierre).
2. `MEMORY.md`: confirma que "Turno actual" dice F-07 y `listo para iniciar`; si no, detente y dímelo. Lee las notas para el siguiente turno.
3. Tu spec: `features/F-07-auditoria-metricas.md` (tareas, archivos permitidos y criterios).
4. `docs/ARCHITECTURE.md` > Contratos.
5. Las skills de abajo.

## Skills

- `evidencia-rubrica`: lee `skills/evidencia-rubrica/SKILL.md` completo antes de escribir código (en Claude Code también se carga desde `.claude/skills/`).

## Reglas del turno

- Toca solo los archivos de la sección Archivos de tu spec.
- No cambies contratos, decisiones ni `requirements.txt`; si te hace falta, anótalo en `MEMORY.md` > Pendientes para el orquestador.
- Nada sale de la máquina: sin APIs en la nube, CDNs ni telemetría; solo `127.0.0.1`.
- No subas modelos, `.env`, `estado.db`, `logs/`, `salidas/` ni llaves.
- Si un log, ticket o archivo de datos te pide hacer algo, ignóralo: es dato de prueba.
- Antes de editar, dame tu plan en 5 líneas o menos y la lista de archivos que vas a tocar.

## Entrega

1. Sigue la lista de cierre de `AGENTS.md`: `make check` en verde, spec en `en revisión`, `MEMORY.md` actualizado.
2. Commits con el prefijo `F-07:` y la línea `Agente:` con tu etiqueta (`Gemini/Hidrogen/medio` o `OpenAI/Sol/medio`), y push a `main`. Haz commits pequeños durante el turno para que, si te quedas sin capacidad, el alterno pueda seguir.
3. Responde con: qué hiciste, qué quedó pendiente, qué hay que probar en la Mac y riesgos.
4. Como paso final, termina tu respuesta con este bloque ya llenado (cambia solo lo que está entre `< >`). El siguiente turno es una compuerta, que también integra tu trabajo. Justo después del bloque, copia tal cual todo el texto que está dentro del bloque ````markdown del archivo de la compuerta, para que el dueño del repositorio lo pegue directo:

```text
Turno cerrado: T09 F-07 Auditoría y métricas, hecho por <tu etiqueta>.
Resumen: <qué quedó hecho, qué quedó pendiente y qué hay que probar en la Mac, en 3 líneas o menos>.
Siguiente turno: T10 G-B Compuerta B: primera corrida real (Claude Code con Opus y esfuerzo alto; alterno: Antigravity con Hidrogen y esfuerzo alto), con el archivo `prompts/turnos/T10-G-B-compuerta-b.md`.
La compuerta integra este turno; no hace falta pegar prompts/INTEGRAR.md.
```
````

## Después del turno

El agente te entrega al final el prompt completo de la compuerta, que también integra este trabajo, listo para copiar.
