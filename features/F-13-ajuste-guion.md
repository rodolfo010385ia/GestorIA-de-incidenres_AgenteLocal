# F-13 · Ajuste del guion al desarrollo terminado

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T17 |
| Agente | Claude/Duet (canal `video-entregable-5` de Claude Duet) |
| Alterno | Gemini/Neon/medio (si el principal se queda sin capacidad) |
| Dónde corre | Claude Duet, leyendo el repositorio en GitHub; el ensayo cronometrado, en tu Mac |
| Depende de | F-12 |
| Skills | `skills/evidencia-rubrica` |
| Rúbrica y requisitos | Las 5 secciones del video, en orden, de 5 a 8 minutos |
| Estado | pendiente |

## Objetivo

Dejar el guion final del video, que coincida con la app real: pantallas, comandos, scripts, tiempos y cifras medidas. Es la versión que T18 convierte en la línea de tiempo de la grabación.

El guion de trabajo es el Claude Doc del canal `video-entregable-5` (17 escenas, unos 7:45, toma continua de las escenas 7 a 12 en 3:00). `docs/GUION_VIDEO.md`, que escribió F-12, queda como la copia final dentro del repositorio.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `docs/GUION_VIDEO.md`
- `docs/EVIDENCIAS.md` (solo para poner cifras y casillas al día)
- El Claude Doc del guion (fuera del repositorio; solo lo edita el principal)

## Tareas

- [ ] Comparar el Claude Doc con `docs/GUION_VIDEO.md` y quedarse con una sola versión; ante una diferencia, manda lo que hace la app real.
- [ ] Revisar contra el repositorio cada comando, script, puerto, ruta y pantalla que el guion nombra (`scripts/`, `Makefile`, `README.md`, `app/tablero.py`). Lo que no exista se cambia por lo que sí existe.
- [ ] Cambiar cada `[MEDIR]` y `[AJUSTAR]` por la cifra real, tomada de `docs/RESULTADOS.md`, `HARDWARE_PLAN.md`, `sbom/`, `MEMORY.md` > Por verificar en la Mac o el paquete de `dist/`. Si una cifra todavía no existe, se anota en "Por verificar en la Mac" y el guion dice de dónde saldrá.
- [ ] Ajustar los tiempos por escena: 5 secciones en el orden de la rúbrica, total entre 5 y 8 minutos (meta: unos 7:45), y la toma continua de las escenas 7 a 12 en 3:00. Si hay un ensayo cronometrado de Rodolfo, manda ese ensayo; si no, estima a 140 palabras por minuto más las esperas reales de la app (arranque de OVMS, primer token, dictamen).
- [ ] Agregar al final del guion la sección **Línea de tiempo de la toma**: una fila por acción de las escenas 7 a 12, con segundo de inicio desde el arranque de la toma, escena, tipo (`terminal`, `navegador`, `red`, `espera`), qué se hace exactamente (comando literal o botón del tablero) y qué se dice. T18 la convierte en `video/acciones.yaml`.
- [ ] Agregar la sección **Narración por escena**: el texto exacto que se dice en cada escena, separado por escena, para grabarlo o generarlo después.
- [ ] Dejar el Claude Doc y `docs/GUION_VIDEO.md` con el mismo contenido.

## Criterios de aceptación

- [ ] El guion no tiene ningún `[MEDIR]` ni `[AJUSTAR]` sin explicar de dónde sale la cifra.
- [ ] Los tiempos suman entre 5 y 8 minutos, las 5 secciones van en orden y las escenas 7 a 12 suman 3:00.
- [ ] Cada comando de la línea de tiempo existe en el repositorio o es un comando del sistema (`lsof`, `ping`, `shasum`, `docker stats`).
- [ ] Cada punto de "Excelente" de la rúbrica sigue en el guion o en `docs/EVIDENCIAS.md`.
- [ ] El Claude Doc y `docs/GUION_VIDEO.md` dicen lo mismo.
- [ ] `make check` en verde.
- [ ] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- Claude Doc del guion (canal `video-entregable-5`)
- `docs/GUION_VIDEO.md` y `docs/EVIDENCIAS.md` (F-12)
- `docs/SDD.md` > Demo del agente, Evidencia y pruebas
- `docs/RESULTADOS.md` (F-10), `README.md`, `SOVEREIGNTY.md` y `RISKS.md` (F-11)
- `skills/evidencia-rubrica/SKILL.md`
