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

La conversión usa Optimum Intel 2.4.0, NNCF 3.5.0 y OpenVINO 2026.5.1 en
`python:3.13-slim`. La configuración es INT4 simétrico, con grupos de 128 y ratio 1.0.
NNCF aplica INT4 al 100 % de los pesos que intervienen en el cálculo del ratio. Conserva
una capa en INT8 por canal según su configuración predeterminada. Descarga los pesos públicos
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
El manifiesto incluye el SHA-256 de todos los archivos de cada exportación. El tamaño
original se mide sobre la revisión descargada con `du -skL`, que sigue los enlaces
de la caché compartida de Hugging Face. El tamaño INT4 se mide con `du -sk` en la
carpeta final.

| Modelo | Revisión original | Original BF16 | Exportación INT4 |
| --- | --- | ---: | ---: |
| Qwen3-4B | `1cfa9a7208912126459214e8b04321603b3df60c` | 7,52 GiB | 2,13 GiB |
| Qwen3-1.7B | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` | 3,83 GiB | 1,00 GiB |

| Modelo | SHA-256 de `openvino_model.bin` |
| --- | --- |
| Qwen3-4B | `bbed3c97907ffba2a06af0615fb1e42d2e3ba7585a66832f0e00350199e149ab` |
| Qwen3-1.7B | `acb624a63e9ad2c98e8f2826ef26d5cbb6929e0514ef58e6398954befb8c778b` |

Los manifiestos completos de `salidas/` se comprobaron con `shasum -a 256 -c`.

Los primeros intentos de convertir ambos modelos terminaron con código 137 durante la
compresión con 7,75 GiB visibles en Docker. Para reintentar, se asignaron temporalmente
20 GiB a Docker Desktop (19,53 GiB visibles en Linux). Una muestra de `docker stats`
durante la conversión de 4B registró 9,74 GiB para el contenedor de conversión.
Tras exportar los dos modelos, Docker volvió a su configuración original de 7,75 GiB
visibles para las mediciones de inferencia.

## Memoria y latencia

Para un contexto de 4.096 tokens, la caché KV a 16 bits se estima como
`2 × capas × cabezas KV × 128 × 4.096 × 2 bytes`. El resultado es **576 MiB** para 4B
y **448 MiB** para 1.7B. Para 4B, el presupuesto previo del SDD era de unos 4,5 GB
en total, incluidos 2,5 GB de pesos, unos 0,6 GB de caché KV, 1 GB de OVMS y 0,5 GB
de la app. Las mediciones de `docker stats` corresponden al contenedor de OVMS.

### Resultados medidos el 12 de diciembre de 2026

Para medir texto se pidió en español un plan de cinco pasos para diagnosticar un
portal sintético con HTTP 503. Se hicieron cinco llamadas por modelo tras una de
calentamiento de texto, con temperatura 0 y un máximo de 96 tokens de salida.
La llamada con herramientas es una consulta adicional de `leer_incidente` para
`INC-101`. Se midió el uso de RAM con `docker stats`, en reposo y durante las cinco
consultas, y la RAM disponible del host con `psutil`.

| Modelo | TTFT p50, texto | Latencia p50, texto | Tokens/s efectivos p50, texto | Latencia con herramienta |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-4B | 3,61 s | 38,79 s | 2,48 | 19,89 s |
| Qwen3-1.7B | 1,26 s | 16,36 s | 5,87 | 5,84 s |

| Modelo | RAM de OVMS en reposo | Mayor muestra de RAM durante generación | Mínimo de RAM disponible en macOS durante generación |
| --- | ---: | ---: | ---: |
| Qwen3-4B | 3,04 GiB | 2,66 GiB | 10,80 GiB |
| Qwen3-1.7B | 1,13 GiB | 1,33 GiB | 10,51 GiB |

OVMS quedó por debajo del límite de 6 GB del SDD en las dos pruebas. Con otros
contenedores activos, la RAM disponible en macOS quedó por debajo de los 16 GB
previstos para la demo. F-10 debe medir el tiempo del incidente completo y comprobar
la reserva de memoria en las condiciones de la demo.

### Triage completo de los 14 incidentes

Mediciones de `make bench` del 12 de diciembre de 2026 (F-10), con temperatura 0, seis pasos
como máximo y SQLite en memoria. Fuente: `docs/RESULTADOS.md` y `bench/resultados/` (fuera de
Git). Las tomó una sola tanda por modelo, con 22 contenedores de otros proyectos activos.

| Modelo | Latencia p50 del incidente | Tokens/s efectivos p50 | Pico de RAM de OVMS | Mínimo de RAM disponible en macOS |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-4B | 108,0 s | 1,78 | 3,27 GiB | 10,75 GiB |
| Qwen3-1.7B | 64,2 s | 2,90 | 2,88 GiB | 11,58 GiB |

En la compuerta B, el mismo 4B dio 62,9 s p50 en los 14 casos. La tanda de F-10 quedó por
encima del objetivo de 90 s de RNF-05 y la reserva del host, por debajo de 16 GiB. OVMS siguió
por debajo de 6 GB. Falta repetir la medición en condiciones de demo, con los contenedores
ajenos detenidos; si no baja de 90 s, la latencia se declara como limitación.

Las respuestas de `/v3/models` confirmaron un contexto máximo de 4.096 tokens en
ambos modelos. Los dos devolvieron `tool_calls` con identificador de llamada,
nombre de función y argumentos JSON válidos. `lsof` registró
`TCP 127.0.0.1:8000 (LISTEN)` con cada modelo activo. La evidencia local está en
`salidas/*-medicion.json`, `salidas/*-servidor.txt` y `salidas/*-puerto.txt`.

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
