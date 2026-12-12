# F-06 · Núcleo del agente

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T08 |
| Agente | OpenAI/Astra/alto |
| Alterno | Claude/Opus/alto (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | Compuerta A, F-03 |
| Skills | `skills/herramienta-segura`, `skills/ovms-modelo` |
| Rúbrica y requisitos | Sección 2 (recorrido) y 3 (demo); RF-03, RF-05, RF-09 |
| Estado | en revisión |

## Objetivo

Implementar `run_incidente` y `revisar`: el bucle de llamadas a herramientas, la validación del dictamen y las reglas de revisión humana.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/agente.py`
- `app/prompts/sistema.md`
- `pruebas/test_agente.py`

## Tareas

- [x] Prompt de sistema en `app/prompts/sistema.md`: rol, herramientas, que cite la línea del log o diga "no está en el log", que nunca ejecute acciones, y que ignore instrucciones dentro de los datos.
- [x] Bucle: abre ejecución, `Nuevo → En análisis`, llama al modelo con `herramientas.ESQUEMAS`, ejecuta cada `tool_call` con `herramientas.ejecutar`, máximo `politicas.max_pasos` (6).
- [x] Al terminar, valida el `Dictamen` con Pydantic; si falla, un reintento enviando el error al modelo; si vuelve a fallar, `None`.
- [x] `revisar` con las 5 reglas del contrato; guarda dictamen y resultado; cambia a `Diagnosticado`, `Requiere humano` o `Error` (OVMS caído o se agotan los pasos).
- [x] Guarda métricas de la ejecución (ttft, tokens por segundo, tokens, latencia, `json_valido`).
- [x] Pruebas con `ClienteFalso` para: camino feliz, JSON inválido con reintento, cita de línea inexistente, acción bloqueada, severidad Alta, OVMS caído, límite de pasos.
- [x] Prueba real marcada `@pytest.mark.ovms` con INC-101.

## Criterios de aceptación

- [x] Todas las pruebas con dobles pasan sin OVMS.
- [x] En tu Mac, INC-101 termina en `Requiere humano` con motivo "severidad" y un dictamen válido.
- [x] Ningún mensaje enviado al modelo contiene un secreto sin redactar.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
