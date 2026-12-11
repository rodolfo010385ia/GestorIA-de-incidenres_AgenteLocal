# F-08 · Modos de ejecución

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T11 |
| Agente | OpenAI/Sol/medio |
| Alterno | Claude/Sonnet/medio (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | Compuerta B |
| Skills | `skills/sqlite-estado` |
| Rúbrica y requisitos | Sección 3 (mecanismos); RF-06, RF-07, RF-08, RF-17 |
| Estado | pendiente |

## Objetivo

Implementar los tres modos de trabajo de la maqueta: por pasos, por intervalos y piloto automático con pausa.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/modos.py`
- `pruebas/test_modos.py`

## Tareas

- [ ] `un_paso`: toma `siguiente_nuevo` y llama a `run_incidente`.
- [ ] `un_intervalo`: procesa hasta `politicas.lote` incidentes.
- [ ] `piloto`: procesa hasta vaciar la cola o hasta que `detener` se active; revisa el evento entre incidentes.
- [ ] Al iniciar cualquier modo, llamar a `db.recuperar_en_analisis` una vez.
- [ ] Que dos modos no procesen el mismo incidente (bloqueo simple en SQLite con `UPDATE … WHERE estado='Nuevo'`).
- [ ] Pruebas con `ClienteFalso`: cola vacía, pausa a mitad, reinicio con un incidente en `En análisis`.

## Criterios de aceptación

- [ ] Los tres modos pasan sus pruebas sin OVMS.
- [ ] Pausar el piloto detiene el trabajo después del incidente en curso, sin dejar estados intermedios.
- [ ] `make check` en verde.
- [ ] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
