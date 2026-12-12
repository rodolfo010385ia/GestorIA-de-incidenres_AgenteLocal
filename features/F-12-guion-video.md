# F-12 · Guion del video y evidencias

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T16 |
| Agente | Gemini/Carbon/medio |
| Alterno | Claude/Haiku/medio (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | F-11 |
| Skills | `skills/evidencia-rubrica` |
| Rúbrica y requisitos | Las 5 secciones del video (5 a 8 minutos) |
| Estado | integrada |

## Objetivo

Escribir el guion del video en el orden de la rúbrica y la lista de evidencias que deben verse en pantalla.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `docs/GUION_VIDEO.md`
- `docs/EVIDENCIAS.md`

## Tareas

- [x] Guion por sección con tiempos (1, 1.5, 2, 1.5 y 1.5 minutos), lo que se dice y lo que se ve, siguiendo SDD > Demo.
- [x] Lista de evidencias con casillas: perfil de la Mac, model card, comando de conversión, tamaños, HARDWARE_PLAN, diagrama, demo en una toma, `lsof`, Wi-Fi apagado, auditoría, tabla de pruebas, caso fallido, componentes locales, matriz, antes y después, SBOM, paquete verificado, SOVEREIGNTY, aprendizajes y limitación.
- [x] Lista de preparación antes de grabar (notificaciones, pestañas, datos reales fuera de pantalla).

## Criterios de aceptación

- [x] Leer el guion en voz alta dura entre 5 y 8 minutos. (993 palabras, 7:06 a 140 ppm; video planeado en 7:30)
- [x] Cada punto de "Excelente" de la rúbrica aparece en el guion o en la lista de evidencias. (tabla de trazabilidad en `docs/EVIDENCIAS.md` > 2)
- [x] `make check` en verde. (ORQ-13: 471 en la Mac. T16: ruff en verde y 470/471 pruebas; falla `test_connect_directo_a_ip_bloqueado[2606:4700::1111]` porque el contenedor de Claude Duet no tiene IPv6. Se repite en la Mac; el turno solo cambió `docs/`)
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
