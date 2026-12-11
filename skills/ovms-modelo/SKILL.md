---
name: ovms-modelo
description: Convertir Qwen3 a INT4 con optimum-cli y servirlo con OpenVINO Model Server en Docker solo en 127.0.0.1, en una Mac Intel. Úsala en F-03, F-06, la compuerta B y cualquier cosa que toque app/llm.py o los scripts del modelo.
---

# Modelo local con OVMS

## Hechos de esta máquina

- MacBook Pro 16" 2019, Intel i9-9880H (8 núcleos), 32 GB de RAM, Radeon Pro 5500M y UHD 630, sin NPU.
- OpenVINO 2026 no publica ruedas para macOS Intel. Por eso la conversión y el servicio corren en contenedores Linux con Docker Desktop. La app de Python corre nativa en la Mac.
- Dispositivo: CPU. La GPU no se usa con OVMS en Docker para Mac; se dice así en el tablero y en el video.

## Conversión (una vez)

```bash
docker run --rm -v "$PWD/modelos:/modelos" python:3.13-slim bash -c \
  "pip install 'optimum-intel[openvino]' && \
   optimum-cli export openvino --model Qwen/Qwen3-4B \
   --task text-generation-with-past --weight-format int4 \
   --sym --group-size 128 --ratio 1.0 /modelos/qwen3-4b-int4-ov"
du -sh modelos/qwen3-4b-int4-ov
```

Repite con `Qwen/Qwen3-1.7B` hacia `modelos/qwen3-1.7b-int4-ov` para el benchmark.

## Servicio

```bash
docker run -d --name ovms -p 127.0.0.1:8000:8000 \
  -v "$PWD/modelos:/modelos:ro" openvino/model_server:2026.5.0 \
  --rest_port 8000 --model_name qwen3-4b \
  --model_path /modelos/qwen3-4b-int4-ov \
  --task text_generation --target_device CPU --tool_parser hermes3
curl -s http://127.0.0.1:8000/v3/models
```

- Siempre `127.0.0.1:` delante del puerto publicado. Comprueba con `lsof -iTCP -sTCP:LISTEN -n -P | grep 8000`.
- Etiqueta de imagen fija; nunca `latest`.
- Verifica las opciones contra la documentación de OVMS 2026.5.0 antes de dar el script por bueno y anota cualquier diferencia en `MEMORY.md`.

## Cliente

```python
from openai import OpenAI
cliente = OpenAI(base_url="http://127.0.0.1:8000/v3", api_key="local")
```

- Temperatura 0, contexto de 4,096 tokens, `max_tokens` acotado.
- Desactiva el modo de razonamiento de Qwen3 (`/no_think` al final del mensaje de sistema, o la opción que documente OVMS) y mide si cambia los aciertos.
- Mide tiempo al primer token con `stream=True`.

## Si algo falla

- Memoria: asigna 8 GB a Docker Desktop. `docker stats ovms --no-stream`.
- Llamadas a herramientas vacías: revisa `--tool_parser` y la plantilla de chat del modelo convertido.
- Lento: reduce el contexto o compara con Qwen3-1.7B; anótalo como limitación, no lo escondas.
