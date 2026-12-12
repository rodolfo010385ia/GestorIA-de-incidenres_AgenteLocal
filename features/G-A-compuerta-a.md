# G-A · Compuerta A: base, seguridad y herramientas

| Campo | Valor |
| --- | --- |
| Tipo | Compuerta |
| Turno | T07 |
| Agente | Claude/Opus/alto |
| Alterno | OpenAI/Astra/alto (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | F-00 a F-05 |
| Skills | `skills/orquestador-turno`, `skills/seguridad-local`, `skills/evidencia-rubrica` |
| Rúbrica y requisitos | Control de calidad |
| Estado | integrada |

## Objetivo

Revisar a fondo lo construido antes de escribir el núcleo del agente.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- MEMORY.md
- docs/ARCHITECTURE.md (solo si hay que ajustar contratos)
- correcciones pequeñas en cualquier archivo, anotadas

## Tareas

- [x] Correr `make check` y `make datos` en limpio.
- [x] Revisar contratos contra el código; ajustar `docs/ARCHITECTURE.md` si F-06 necesitará algo distinto y avisar en `MEMORY.md`.
- [x] Revisar seguridad: rutas, redacción, guardia, políticas. Intentar romperlas con 3 casos nuevos.
- [x] Revisar que F-03 dejó OVMS y el cliente funcionando en la Mac (o anotar qué falta).
- [x] Poner el tag `compuerta-a`.

## Criterios de aceptación

- [x] Lista de hallazgos en `MEMORY.md` con su estado.
- [x] Ningún hallazgo de seguridad abierto.
- [x] Tag `compuerta-a` en `main`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
