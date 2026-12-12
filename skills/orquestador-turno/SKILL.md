---
name: orquestador-turno
description: Abrir, integrar y cerrar turnos del Gestor IA de Incidentes. Úsala al iniciar o terminar cualquier turno, al integrar el trabajo de otro agente o en una compuerta.
---

# Orquestador de turnos

El proyecto se construye con varios agentes en un solo worktree y una sola rama (`main`), uno a la vez. Esta skill dice cómo pasar el turno sin romper nada.

## Si eres un implementador

1. `git pull --ff-only`. Lee `MEMORY.md` > Turno actual: debe nombrar tu feature y decir `listo para iniciar`. Si no, detente.
2. Cambia el estado a `en curso` con tu etiqueta de agente y haz un commit corto (`F-0X: inicia turno`).
3. Trabaja solo en los archivos de tu spec.
4. Al terminar, sigue la lista de cierre de `AGENTS.md`.
5. Como último paso, entrega el bloque que trae tu prompt de turno, ya llenado: el prompt del orquestador con tu feature, tu turno y tu etiqueta, o el siguiente turno cuando el que sigue es una compuerta o tú eres la compuerta.

## Si eres el orquestador (integración)

1. `git pull --ff-only` y `git log --oneline <último tag o turno anterior>..HEAD`.
2. Revisa el diff con `git diff <base>..HEAD --stat` y luego por archivo:
   - ¿Tocó solo archivos de su spec? Si tocó otros, decide: aceptar y anotar, o revertir esa parte con un commit nuevo.
   - ¿Respeta `docs/ARCHITECTURE.md` > Contratos? `pruebas/test_contratos.py` debe pasar.
   - ¿Hay secretos, datos reales, modelos o logs en el diff? `git diff <base>..HEAD | grep -nE 'Bearer |sk-|AKIA|BEGIN .*PRIVATE'`.
   - ¿Abre conexiones fuera de 127.0.0.1? Busca `http://`, `https://`, `requests`, `urllib`, `socket` en el diff.
3. `make check`. Si falla, arregla lo menor tú mismo; si no es menor, `git revert` de los commits del turno y reabre el turno con notas.
4. Resuelve "Pendientes para el orquestador": dependencias nuevas en `requirements.txt` (versión fija), cambios de contrato (actualiza `docs/ARCHITECTURE.md`, `app/esquemas.py`, `pruebas/test_contratos.py` y avisa a quién afecta).
5. Marca la feature como `integrada` en `MEMORY.md` y en su spec. Agrega la fila de bitácora del orquestador.
6. Abre el siguiente turno según `docs/PLAN.md`: "Turno actual" con feature, agente y `listo para iniciar`. Escribe en "Notas para el siguiente turno" lo que el próximo agente debe saber (máximo 5 viñetas).
7. Commit `ORQ: integra F-0X y abre F-0Y` (con la línea `Agente:` del orquestador) y `git push`.
8. Responde al dueño del repositorio con el resultado y, si todo salió bien, el prompt completo del siguiente turno, listo para copiar: una línea con dónde pegarlo (herramienta, modelo, esfuerzo y alterno, de la tabla de su archivo en `prompts/turnos/`) y luego, tal cual, todo el texto que está dentro del bloque ````markdown de ese archivo. Si reabriste el turno, da el prompt completo de ese mismo turno, con tus notas de lo que hay que corregir al principio. Así nadie tiene que buscar ni armar el prompt.

## Si es una compuerta

Además de lo anterior, sigue la spec `features/G-*.md`, deja los hallazgos en `MEMORY.md` > Decisiones o Pendientes, y pon el tag: `git tag -a compuerta-a -m "Compuerta A"` y `git push --tags`.

## Nunca

- `git push --force`, `git reset --hard` sobre commits ya subidos, o borrar ramas o tags.
- Abrir dos turnos a la vez.
- Cambiar una decisión sin escribir el motivo.
