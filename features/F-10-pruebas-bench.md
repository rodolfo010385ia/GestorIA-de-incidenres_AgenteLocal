# F-10 · Pruebas, benchmark y mitigación

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T13 |
| Agente | OpenAI/Sol/alto |
| Alterno | Gemini/Hidrogen/alto (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac con el modelo |
| Depende de | F-09 |
| Skills | `skills/evidencia-rubrica`, `skills/seguridad-local` |
| Rúbrica y requisitos | Sección 4 (tabla, caso fallido, hipótesis) y 5 (antes y después) |
| Estado | en revisión |

## Objetivo

Producir toda la evidencia medible: tabla de pruebas de 4 categorías más reproducibilidad, benchmark 1.7B contra 4B, caso fallido con su ajuste y la mitigación antes y después.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `scripts/bench.py`
- `scripts/prueba_salida.py`
- `scripts/contar_secretos.py`
- `pruebas/test_casos.py`
- `docs/RESULTADOS.md`

## Tareas

- [x] `test_casos.py`: los casos de la tabla del SDD (comportamiento, localidad, hardware, runtime, reproducibilidad), con marcas `ovms` donde haga falta.
- [x] `bench.py --modelo qwen3-1.7b|qwen3-4b`: corre los 14 incidentes, compara con `datos/esperados.csv` y guarda aciertos de app, cita válida, latencia p50 y tokens por segundo en `bench/resultados/` (fuera de git) y un resumen en `docs/RESULTADOS.md`.
- [x] `prueba_salida.py`: intenta salir a internet con la guardia activa y muestra el bloqueo en la auditoría.
- [x] `contar_secretos.py`: cuenta secretos en dictámenes, pasos y auditoría; correr con redacción apagada (solo en una base de prueba) y activa sobre los mismos 14 casos.
- [x] Reproducibilidad: INC-101 tres veces con temperatura 0.
- [x] Documentar el caso fallido (causa inventada) antes y después del ajuste de cita obligatoria.
- [x] Decir si la hipótesis 1.7B contra 4B se cumplió y qué prueba no se hizo.

## Criterios de aceptación

- [x] `docs/RESULTADOS.md` tiene la tabla de 4 categorías con resultados reales, el benchmark, el antes y después con números, el caso fallido y la hipótesis.
- [x] La redacción apagada nunca queda en `politicas/bloqueada.yaml` (solo en la base de prueba).
- [x] Los resultados se pueden repetir con `make bench`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
