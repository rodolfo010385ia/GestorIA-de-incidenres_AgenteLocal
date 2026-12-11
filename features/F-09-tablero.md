# F-09 · Tablero Streamlit

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T12 |
| Agente | Gemini/Hidrogen/alto |
| Alterno | Claude/Sonnet/alto (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac |
| Depende de | F-08 |
| Skills | `skills/streamlit-tablero` |
| Rúbrica y requisitos | Sección 3 (demo) y 4 (métricas en pantalla); RF-06 a RF-16, RNF-13 |
| Estado | pendiente |

## Objetivo

Construir el tablero en Streamlit siguiendo `docs/maqueta/index.html`: panel izquierdo de modelo y máquina, KPIs, tabla de incidentes, detalle con log, bandeja humana, modos y selector día/noche.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/tablero.py`
- `app/estilo.css`
- `scripts/iniciar_tablero.sh`
- `pruebas/test_tablero.py`

## Tareas

- [ ] Abrir la maqueta en el navegador y reproducir su distribución: panel izquierdo (modelo, precisión, runtime, dispositivos, CPU, RAM, GPU, NPU), KPIs, Última respuesta, tabla con filtros por estado, detalle del incidente, botón Ver log, bandeja de intervención humana con Aprobar, Corregir y Rechazar, selector de modo con Siguiente y Pausa, campos Cada (s) e Incidentes por intervalo, umbral de confianza, y Agregar incidente.
- [ ] Tema galáctico serio de noche y versión de día; selector de luna y sol arriba a la derecha; la elección se guarda en `salidas/preferencias.json` (RF-16).
- [ ] Panel izquierdo con `st.fragment(run_every=1)` leyendo `metricas.instantanea()`; modo intervalos con `st.fragment(run_every=N)`.
- [ ] Aprobar o Corregir escribe `salidas/INC-xxx.json` (RF-15) y registra la revisión.
- [ ] Cambios de umbral, modo, N, K y modelo pasan por `politicas.guardar_ajustable`.
- [ ] `iniciar_tablero.sh` con `--server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false`.
- [ ] Prueba con `streamlit.testing.v1.AppTest` que abre la app, selecciona INC-101 y ve su detalle.

## Criterios de aceptación

- [ ] Se ve como la maqueta (comparar lado a lado y anotar diferencias aceptadas en `MEMORY.md`).
- [ ] Controles de 44 px o más y uso con teclado (RNF-13).
- [ ] Nada del tablero carga recursos externos (fuentes, CDNs).
- [ ] `make check` en verde.
- [ ] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
