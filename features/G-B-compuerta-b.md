# G-B · Compuerta B: primera corrida real

| Campo | Valor |
| --- | --- |
| Tipo | Compuerta |
| Turno | T10 |
| Agente | Claude/Opus/alto |
| Alterno | Gemini/Hidrogen/alto (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac |
| Depende de | F-06, F-07 |
| Skills | `skills/orquestador-turno`, `skills/ovms-modelo`, `skills/evidencia-rubrica` |
| Rúbrica y requisitos | Control de calidad; ensayo de las secciones 3 y 4 |
| Estado | integrada |

## Objetivo

Correr INC-101 de punta a punta en la Mac y decidir ajustes antes de la interfaz.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- MEMORY.md
- docs/ARCHITECTURE.md (si hace falta)
- correcciones pequeñas, anotadas

## Tareas

- [x] En la Mac: OVMS arriba, `make datos`, correr INC-101 desde un script corto y revisar el dictamen, los pasos, la auditoría y las métricas.
- [x] Medir latencia y memoria y compararlas con RNF-05 y RNF-06; actualizar `HARDWARE_PLAN.md` vía Pendientes si cambian. RNF-05 cumple (p50 62,9 s); RNF-06 cumple en OVMS (3,58 GiB) pero no en RAM libre (11,78 GB) con otros contenedores; anotado en Por verificar.
- [x] Correr los 14 incidentes una vez y anotar aciertos aproximados.
- [x] Ajustar el prompt o los límites si el agente falla de forma sistemática (anotar el antes y después: sirve como caso fallido). Ninguna falla fue sistemática: no se cambió el prompt; INC-110 queda propuesto como caso fallido para F-10 (MEMORY.md > HB-03).
- [x] Poner el tag `compuerta-b`.

## Criterios de aceptación

- [x] INC-101 funciona en la Mac con Wi-Fi encendido y apagado.
- [x] Hallazgos y cifras en `MEMORY.md`.
- [x] Tag `compuerta-b`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
