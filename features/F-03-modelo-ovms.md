# F-03 · Modelo y OVMS

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T04 |
| Agente | OpenAI/Sol/alto |
| Alterno | Claude/Sonnet/alto (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac con Docker |
| Depende de | F-00 |
| Skills | `skills/ovms-modelo` |
| Rúbrica y requisitos | Sección 1 (perfil de máquina) y 2 (model card, conversión, tamaños, HARDWARE_PLAN) |
| Estado | en revisión |

## Objetivo

Convertir Qwen3-4B y Qwen3-1.7B a INT4, servirlos con OVMS solo en 127.0.0.1 y escribir el cliente `app/llm.py` y `HARDWARE_PLAN.md`.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `scripts/convertir_modelo.sh`
- `scripts/iniciar_ovms.sh`
- `scripts/perfil_maquina.sh`
- `scripts/hash_modelo.sh`
- `app/llm.py`
- `pruebas/test_llm.py`
- `HARDWARE_PLAN.md`

## Tareas

- [x] `perfil_maquina.sh`: CPU, núcleos, RAM, GPU (`system_profiler SPDisplaysDataType`), NPU (ninguna), versión de macOS y de Docker. Salida en texto y en `salidas/perfil_maquina.json`.
- [x] `convertir_modelo.sh <modelo> <salida>` con el comando del SDD (contenedor `python:3.13-slim`, `--weight-format int4 --sym --group-size 128 --ratio 1.0`), y que imprima `du -sh` antes y después.
- [x] `iniciar_ovms.sh` con imagen fija `openvino/model_server:2026.5.0`, `-p 127.0.0.1:8000:8000`, volumen de solo lectura, `--tool_parser hermes3`, `--target_device CPU`; espera a que `/v3/models` responda. Verificar las opciones contra la documentación de esa versión y anotar diferencias en `MEMORY.md`.
- [x] `hash_modelo.sh` con SHA-256 de los archivos del modelo convertido.
- [x] `app/llm.py` según el contrato: mide tiempo al primer token con streaming, tokens por segundo y latencia; desactiva el razonamiento de Qwen3 (`/no_think` o la opción que documente OVMS).
- [x] Prueba con `ClienteFalso` para la forma de la respuesta y una prueba marcada `@pytest.mark.ovms` que solo corre si OVMS responde.
- [x] `HARDWARE_PLAN.md`: perfil, modelo y licencia, precisión, runtime, dispositivo, comando de conversión, tamaños antes y después, estimación y medición real de memoria, hash, opción de nube y latencia medida.

## Criterios de aceptación

- [x] En tu Mac: `scripts/iniciar_ovms.sh` deja OVMS en `127.0.0.1:8000` y `lsof -iTCP -sTCP:LISTEN -n -P` no muestra `*:8000`.
- [x] Una llamada de chat con herramientas regresa `tool_calls` válidos.
- [x] `HARDWARE_PLAN.md` tiene cifras medidas, no solo estimadas.
- [x] Los modelos quedan en `modelos/`, que está en `.gitignore`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Notas

Este turno debe correr en tu Mac con Docker Desktop (8 GB asignados). Si el agente corre en la nube, que escriba los scripts y te deje los comandos para correrlos tú.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
