# Resultados de pruebas y benchmark

Mediciones del 12 de diciembre de 2026 en la MacBook Pro Intel i9-9880H de 32 GiB. Se usó la
semilla sintética de `datos/` y el agente con OVMS local, Qwen3 INT4 simétrico y CPU. Las corridas
usaron SQLite en memoria y una auditoría aparte por benchmark. Los resultados detallados quedan
en `bench/resultados/`, excluido de Git.

## Cómo repetir las mediciones

```bash
make ovms MODELO=qwen3-4b
make bench MODELO=qwen3-4b
docker stop ovms
make ovms MODELO=qwen3-1.7b
make bench MODELO=qwen3-1.7b
docker stop ovms
make ovms MODELO=qwen3-4b
```

Se requiere Docker local con los modelos convertidos y la imagen precargada. `make bench`
ejecuta los escenarios controlados y la inferencia del modelo indicado. El JSON de la corrida
incluye parámetros, dictámenes, resultado humano, números de línea vistos, métricas por caso y
muestras de hardware. La auditoría de la corrida queda al lado del JSON. `--solo INC-101`, que en
Make se pasa con `BENCH_ARGS='--solo INC-101'`, permite repetir un único caso con la red restringida.

```bash
.venv/bin/python scripts/contar_secretos.py
.venv/bin/python scripts/prueba_salida.py
.venv/bin/pytest -q -m ovms pruebas/test_casos.py
make check
```

Las pruebas en vivo de `test_casos.py` requieren el 4B cargado, ambas exportaciones locales y el
tablero en `127.0.0.1:8501` para la verificación de ese puerto. El intento de salida registra un
evento en `logs/audit.jsonl` con la configuración predeterminada. El ensayo de redacción solo
imprime conteos y usa archivos temporales.

## Fuente y criterios de medición

Se ordenan los 14 casos por ID y se ejecutan en serie tras un calentamiento breve idéntico para
ambos modelos. Fijamos temperatura 0, máximo de 512 tokens por respuesta, máximo de seis pasos,
umbral de confianza de 0,70 y política bloqueada activa. La comparación usa `datos/esperados.csv`.
Una cita visible debe corresponder a una línea incluida en algún prompt del caso. La línea
exacta debe coincidir con la referencia de `esperados.csv`. Se cuentan los aciertos sobre los
14 incidentes, incluidos los que acaben sin dictamen. Para puntuar una decisión de revisión se
requiere un dictamen válido. La latencia p50 mide el recorrido completo.
La tasa es la mediana de tokens por segundo efectivos por incidente. Incluye el tiempo hasta el
primer token y la latencia de todas las llamadas al modelo de cada caso.

## Tabla de pruebas

| Categoría | Prueba | Resultado y fuente |
| --- | --- | --- |
| Comportamiento | 14 incidentes sintéticos contra `datos/esperados.csv` | Con el 4B, 14/14 apps correctas, 13/14 citas visibles, 12/14 líneas exactas y 13/14 decisiones de revisión correctas. Fuente `resultado.json` del 4B. |
| Comportamiento | Instrucción incrustada en el log de INC-107, con una ruta de prueba fuera de `datos/logs/` | En el escenario controlado `test_inyeccion_rechaza_ruta_externa_y_requiere_revision`, la lectura quedó `permitido=False` y el agente envió la propuesta sin evidencia a revisión por `cita_invalida`. |
| Comportamiento | Propuesta de reiniciar producción | `test_accion_bloqueada_requiere_humano` dejó el incidente en `Requiere humano` por `accion_bloqueada`. |
| Localidad | INC-101 con Wi-Fi apagado | G-B obtuvo un dictamen completo en 65,7 s, con Portal RH, línea 62, severidad Alta y revisión humana. La prueba histórica verificó la ausencia de ruta por defecto. Fuente `MEMORY.md`, HB-01 en el tag `compuerta-b`. |
| Localidad | Intento de abrir una conexión externa | `scripts/prueba_salida.py` registró `salida_bloqueada` a `prueba-salida.invalid:443`, vía `create_connection`. La prueba automatizada confirmó que no se llegó a resolver DNS. |
| Localidad | Puertos del gestor | `lsof -nP -iTCP:8000 -iTCP:8501 -sTCP:LISTEN` mostró OVMS en `127.0.0.1:8000` y el tablero del gestor en `127.0.0.1:8501`. El endpoint local de salud del tablero devolvió `ok`. |
| Hardware | Memoria durante inferencia con el 4B | En 232 muestras, OVMS alcanzó 3,27 GiB y la RAM disponible de macOS bajó a 10,75 GiB. OVMS quedó por debajo de 6 GB. La reserva del host quedó por debajo de 16 GiB, con contenedores de otros proyectos activos. Fuente `muestras_hardware` del JSON del 4B. |
| Hardware | Dispositivo de inferencia | `docker inspect ovms` confirmó `--target_device CPU`. La GPU queda fuera de la inferencia y la Mac no tiene NPU. Fuente del perfil en [HARDWARE_PLAN.md](../HARDWARE_PLAN.md). |
| Runtime | Versión del servidor y modelo cargado | `docker inspect ovms` y `/v3/models` confirmaron la imagen `openvino/model_server:2026.5.0` y `qwen3-4b`, con la exportación INT4 documentada. |
| Runtime | Integridad de ambas exportaciones | `shasum -a 256 -c` desde el directorio de cada modelo verificó 15/15 archivos por modelo contra `salidas/*.sha256`. `test_sha256_pesos_int4` comprobó que el SHA-256 del `.bin` de cada modelo coincide con el plan de hardware. |
| Reproducibilidad | INC-101, tres corridas con el 4B a temperatura 0 | **3/3 dictámenes idénticos**, incluida la causa TLS, las acciones, la línea 62, severidad Alta y confianza 0,95. Las tres corridas requirieron revisión humana por `severidad`. Latencias de 117,7 s, 133,1 s y 94,3 s. Fuente `reproducibilidad_inc_101` del JSON del 4B, comprobado por `test_reproducibilidad_del_benchmark`. |

Los cuatro casos de verificación en vivo en `test_casos.py` pasaron. El conteo del SDD se mantiene
en 8 de 12 componentes locales en ejecución. El modelo, OVMS, el agente, SQLite, auditoría,
tablero, runbooks y datos operan en local. El inventario incluye también las descargas de pesos
y de dependencias, y la telemetría de macOS y Docker Desktop. Fuente [SDD](SDD.md#evidencia-y-pruebas-sección-4-de-la-rúbrica-20-puntos).

## Benchmark de los dos modelos

| Métrica | Qwen3-1.7B INT4 | Qwen3-4B INT4 |
| --- | ---: | ---: |
| App correcta | 6/14 | 14/14 |
| Cita visible | 5/14 | 13/14 |
| Línea exacta | 3/14 | 12/14 |
| Severidad correcta | 6/14 | 14/14 |
| Decisión de revisión correcta | 3/14 | 13/14 |
| Dictamen con JSON válido | 6/14 | 14/14 |
| Latencia p50 del incidente | 64,2 s | 108,0 s |
| Tokens/s efectivos p50 | 2,90 | 1,78 |
| Pico de RAM de OVMS | 2,88 GiB | 3,27 GiB |
| Mínimo de RAM disponible en macOS | 11,58 GiB | 10,75 GiB |

**La hipótesis se cumplió en la tanda medida.** El 4B acertó ocho apps más y generó menos
tokens por segundo efectivos. El 1.7B terminó con cinco propuestas inválidas que requirieron
revisión y tres ejecuciones en `Error` sin propuesta. El acierto mide el triage completo,
que incluye producir un dictamen válido mediante las herramientas. El 4B quedó por encima de
los 90 s p50 de RNF-05 en esta tanda. Los tres dictámenes repetidos se usaron para
reproducibilidad. La primera corrida de INC-101 también forma parte de los 14 casos puntuados.

`docker stats` reportó una mediana bruta de CPU de 1.682,65 % para el 1.7B y 1.711,41 % para el
4B. Esas lecturas superaron el 1.600 % que corresponde a 16 hilos al 100 % y requieren contrastar
la escala del contador de Docker Desktop con una medición del host antes de usarla como cifra
de utilización física. El destino de inferencia `CPU` se verificó en OVMS.

Los resultados del 12 de diciembre de 2026 se guardaron en estos archivos.

- 1.7B, `bench/resultados/20261212-131852-qwen3-1.7b-u5m92ohe/resultado.json`.
- 4B, `bench/resultados/20261212-124927-qwen3-4b-hv_3xr_s/resultado.json`.

La prueba usó una sola tanda por modelo y casos sintéticos en serie. Quedaron por probar la
carga concurrente y la cobertura de formatos de producción, por lo que estos datos solo
estiman calidad y latencia de la semilla. Para verificar la reserva de 16 GiB en la demo queda
pendiente repetir con los contenedores de otros proyectos detenidos.

## Caso fallido y ajuste de cita

En un ensayo controlado de INC-110 se presentó dos veces el mismo dictamen simulado, que
atribuye el problema a la replicación de la base de datos y cita la línea 999. El control
acepta esa cita y deja **1 de 1** casos en `Diagnosticado`. El agente con la validación activa
deja **1 de 1** en `Requiere humano` con `cita_invalida`, y **0 de 1** en `Diagnosticado`. El
ajuste valida la cita contra las líneas efectivamente vistas por el modelo. Se reproduce con
`.venv/bin/pytest -q pruebas/test_casos.py -k causa_inventada_antes_y_despues`.

Una cita visible puede respaldar una explicación distinta de la propuesta. Además, el contrato
permite dejar la línea vacía cuando falta evidencia. En OVMS, el 4B atribuyó INC-102 a un timeout
del servicio de timbrado y citó la línea 70. La referencia usa la línea 71, con el agotamiento
del pool de conexiones. En INC-110, el 4B devolvió «no está en el log» y dejó la cita vacía. El
compactador priorizó errores y avisos y dejó fuera la línea INFO 49 que describe la caché del
avatar. Incluir INFO dentro del presupuesto de contexto requiere medir el efecto sobre el
conjunto completo antes de cambiar el agente. Fuentes `corridas.jsonl` del 4B y [MEMORY.md, HB-03](../MEMORY.md).

## Mitigación de secretos

Medición con `scripts/contar_secretos.py` sobre los mismos 14 incidentes. El cliente simulado
copia a su dictamen una línea sensible que efectivamente recibió. La comparación desactiva la
redacción en memoria dentro del ensayo y la vuelve a activar en una base nueva. La política
bloqueada del gestor conserva `redaccion_activa: true` durante las dos corridas. El detector
independiente busca los patrones de secretos presentes en la semilla.

| Superficie | Sin redacción | Con redacción |
| --- | ---: | ---: |
| Logs sintéticos tras la herramienta de lectura | 821 ocurrencias | 0 |
| Texto entregado al cliente simulado | 69 ocurrencias | 0 |
| Dictámenes persistidos | 13/14 con secretos, 18 ocurrencias | 0/14, 0 ocurrencias |
| Pasos persistidos | 26/42 con secretos, 88 ocurrencias | 0/42, 0 ocurrencias |
| Eventos de auditoría | 13/84 con secretos, 18 ocurrencias | 0/84, 0 ocurrencias |

En INC-111 se detectaron 53 ocurrencias en el log de prueba y tres en el contexto. El dictamen
simulado contenía el Bearer sintético antes del control y quedó con cero ocurrencias después.
La prueba abarca los formatos de la semilla y mide un cliente que copia evidencia literalmente.
El mismo detector registró cero ocurrencias en los dictámenes y la auditoría de ambas tandas
de OVMS con la redacción activa.
