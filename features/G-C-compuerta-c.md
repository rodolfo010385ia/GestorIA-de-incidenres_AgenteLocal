# G-C · Compuerta C: revisión contra la rúbrica

| Campo | Valor |
| --- | --- |
| Tipo | Compuerta |
| Turno | T14 |
| Agente | Claude/Opus/alto |
| Alterno | OpenAI/Astra/alto (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac |
| Depende de | F-10 |
| Skills | `skills/orquestador-turno`, `skills/evidencia-rubrica`, `skills/seguridad-local` |
| Rúbrica y requisitos | Las 5 secciones |
| Estado | integrada |

## Objetivo

Verificar el proyecto completo contra la rúbrica y el SDD antes de empaquetar.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- MEMORY.md
- correcciones pequeñas, anotadas

## Tareas

- [x] Recorrer `docs/SDD.md` > Trazabilidad y > Criterios de aceptación y marcar cada punto con su evidencia. En `MEMORY.md` > Compuerta C.
- [x] Instalar desde el README en una carpeta limpia y correr INC-101. El README aún no trae pasos (F-11); con los comandos de `Makefile` el clon limpio instala, pasa `make check` y da el dictamen de INC-101 (126,5 s), aprobado desde el tablero.
- [x] Revisar `lsof`, Wi-Fi apagado, auditoría y que no haya secretos en ningún archivo del repo (`git grep` con los patrones de redacción). Wi-Fi apagado: evidencia de G-B (HB-01); apagarlo aquí cortaba la sesión del evaluador, se repite en F-14.
- [x] Lista de lo que falta para F-11 y F-12.
- [x] Poner el tag `compuerta-c`.

## Criterios de aceptación

- [x] Cada criterio de aceptación tiene evidencia o una tarea asignada.
- [x] Tag `compuerta-c`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
