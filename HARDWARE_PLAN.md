# Plan de hardware · Gestor IA de Incidentes

## Mac de referencia

Perfil medido con `scripts/perfil_maquina.sh` el 11 de diciembre de 2026.

| Componente | Medición |
| --- | --- |
| Equipo y sistema | MacBook Pro de 16 pulgadas (2019, MacBookPro16,1), macOS 26.7.3, x86-64 |
| CPU | Intel Core i9-9880H a 2,30 GHz, 8 núcleos físicos y 16 lógicos |
| RAM | 32 GiB en el host, 7,75 GiB visibles en la VM de Docker |
| GPU | AMD Radeon Pro 5500M con 8 GB, Intel UHD Graphics 630 con 1.536 MB de RAM compartida |
| NPU | Ninguna |
| Docker | Docker Desktop 4.102.0, CLI 29.9.3, motor Linux 29.10.1 |

OVMS 2026.5.0 y la conversión corren en contenedores Linux de 64 bits. La app corre con
Python 3.12 en macOS. La inferencia usa la CPU.

## Modelos y conversión

| Uso | Modelo original | Parámetros | Capas y cabezas KV | Licencia |
| --- | --- | --- | --- | --- |
| Principal | [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) | 4,0 mil millones | 36 capas, 8 cabezas KV | Apache 2.0 |
| Comparación | [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | 1,7 mil millones | 28 capas, 8 cabezas KV | Apache 2.0 |

La conversión usa Optimum Intel y NNCF en `python:3.13-slim`. La configuración de pesos
es INT4 simétrico, con grupos de 128 y ratio 1.0. El exportador establece la precisión
de los componentes especiales según su política de compresión. Descarga los pesos públicos
originales de una revisión fija, imprime el tamaño antes y después, y registra la revisión
de origen y las versiones de las dependencias dentro de cada exportación. Limita a 4.096
tokens el contexto del modelo que carga OVMS mediante `max_position_embeddings`.

```bash
mkdir -p salidas
scripts/convertir_modelo.sh Qwen/Qwen3-4B modelos/qwen3-4b-int4-ov
scripts/convertir_modelo.sh Qwen/Qwen3-1.7B modelos/qwen3-1.7b-int4-ov

# Comando de exportación que ejecuta el script dentro del contenedor
optimum-cli export openvino --model "$origen" --task text-generation-with-past \
  --weight-format int4 --sym --group-size 128 --ratio 1.0 "$salida"

scripts/hash_modelo.sh modelos/qwen3-4b-int4-ov > salidas/qwen3-4b.sha256
scripts/hash_modelo.sh modelos/qwen3-1.7b-int4-ov > salidas/qwen3-1.7b.sha256
```

Los pesos originales, los archivos convertidos y la caché de descarga viven en `modelos/`.
El manifiesto incluye el SHA-256 de todos los archivos de cada exportación.
La primera conversión de 1.7B terminó con código 137 durante la compresión con 7,75 GiB
visibles en Docker. El pico de memoria de la exportación se analiza por separado del
consumo de OVMS al cargar los pesos ya comprimidos.

## Memoria y latencia

Para un contexto de 4.096 tokens, la caché KV a 16 bits se estima como
`2 × capas × cabezas KV × 128 × 4.096 × 2 bytes`. El resultado es **576 MiB** para 4B
y **448 MiB** para 1.7B. Para 4B, el presupuesto previo del SDD era de unos 4,5 GB
en total, incluidos 2,5 GB de pesos, unos 0,6 GB de caché KV, 1 GB de OVMS y 0,5 GB
de la app. Las mediciones de `docker stats` corresponden al contenedor de OVMS.

### Repetición de la prueba local

```bash
docker pull openvino/model_server:2026.5.0  # Solo para preparar una instalación nueva
scripts/iniciar_ovms.sh
lsof -nP -iTCP:8000 -sTCP:LISTEN
.venv/bin/pytest -q -m ovms pruebas/test_llm.py
docker stats --no-stream ovms
```

El script publica el puerto únicamente en `127.0.0.1:8000`. Para probar el segundo
modelo, detén el contenedor con `docker stop ovms` e inicia
`scripts/iniciar_ovms.sh qwen3-1.7b`. Se carga un modelo por vez, en CPU, con
`hermes3` y Continuous Batching para solicitar `usage` al final del flujo. El cliente
pasa `chat_template_kwargs.enable_thinking=false`. El TTFT se cuenta hasta el primer
fragmento de texto o de herramienta recibido. La tasa efectiva divide los tokens de salida
de OVMS por el tiempo total de la llamada, incluida la espera inicial.
[API de chat de OVMS](https://docs.openvino.ai/2026/model-server/ovms_docs_rest_api_chat.html).

### Alternativa de infraestructura

Si el hardware local fuera insuficiente, el mismo contenedor podría ejecutarse en un
servidor interno o en una VM privada de la organización con CPU Xeon. Esto requeriría
revisar la arquitectura y las reglas de soberanía antes de permitir el envío de datos a
otra máquina. La instalación de referencia mantiene la inferencia y los incidentes en
la Mac.
