# Guion del video · Gestor IA de Incidentes (Unidad 5)

Versión de F-12 (turno T16, 12 de diciembre de 2026). Parte del guion de trabajo de 17 escenas del canal `video-entregable-5` y lo ajusta al orden y los tiempos del SDD > Demo, con las cifras ya medidas en el repositorio. F-13 lo revisa contra la app real y F-14 lo graba.

## Resumen

| Sección | Escenas | Tiempo | Duración | Puntos |
| --- | --- | --- | --- | ---: |
| 1. Problema y afirmación de localidad | 1 y 2 | 0:00 a 1:00 | 1:00 | 15 |
| 2. Diseño y ajuste de hardware | 3 a 6 | 1:00 a 2:30 | 1:30 | 20 |
| 3. Demo del agente (empieza la toma continua) | 7 a 10 | 2:30 a 4:30 | 2:00 | 25 |
| 4. Evidencia y pruebas (la toma termina en la escena 13) | 11 a 13 | 4:30 a 6:00 | 1:30 | 20 |
| 5. Riesgos y entrega | 14 a 17 | 6:00 a 7:30 | 1:30 | 20 |
| **Total** | 17 | | **7:30** | 100 |

- Quedan 30 segundos de margen antes del minuto 8. Lo que pase del minuto 8 no se califica.
- La toma continua va de la escena 7 a la 13 (2:30 a 6:00, hasta 3:30). Las secciones 1, 2 y 5 se graban aparte y se editan.
- Narración: 1009 palabras. A 140 palabras por minuto, leerla en voz alta toma 7:12 (ver "Duración de la lectura" al final).
- En Mac, el Monitor de Actividad hace el papel del Administrador de tareas y `lsof` el de `netstat -ano`. Se dice una vez en voz alta.

## Reglas para leer y grabar

- **Todo lo que se dice se ve en pantalla en ese momento.** Lo que no se lee en pantalla no cuenta como evidencia.
- **Cifras:** todas salen de `docs/RESULTADOS.md`, `HARDWARE_PLAN.md`, `SOVEREIGNTY.md`, `RISKS.md` o `MEMORY.md`. No se calculan otras.
- **[LEER EN PANTALLA]** marca un valor que se dice tal como lo muestra la app en la toma (latencias de esa corrida). No se memoriza una cifra vieja.
- **[VERIFICAR EN ENSAYO]** marca un detalle que solo se confirma en la Mac (nombre de un proceso, tiempo de arranque). Lo cierra F-13 o el ensayo de F-14.
- **Frases fijas:** "inferencia local, offline-capable", nunca "100 % privado". No decir que el contenedor de OVMS no puede salir a internet: usa la red `bridge` de Docker y conserva ruta de salida (ORQ-12). La prueba sin red es con el Wi-Fi apagado.
- **No afirmar** que el agente eligió un runbook en INC-101 (HC-09: el modelo pasa directo a `proponer_accion`) ni usar el porcentaje de `docker stats` como CPU física (HC-11: pasa de 1.600 %). La CPU se muestra en el Monitor de Actividad.

---

## Sección 1 · Problema y afirmación de localidad (0:00 a 1:00)

### Escena 1 · 0:00 a 0:25 (25 s) · Situación, brecha, impacto y necesidad

**Pantalla:** el tablero en `127.0.0.1:8501`, modo noche, con los 14 incidentes en `Nuevo`. Encima, la tabla del problema de `docs/SDD.md` (Situación, Brecha, Impacto, Necesidad).

**Narración:**

> Coordino el soporte de unas cincuenta aplicaciones web que fallan a diario. Hoy el triage es manual: depende de quién esté de guardia, tarda y asigna mal tickets. Y los logs traen correos, IPs y tokens que no puedo pegar en un chat en la nube. Necesito un primer diagnóstico local, con evidencia y con una persona decidiendo.

**Criterio:** 1 · situación, brecha, impacto y necesidad; la carga pertenece a la máquina local por datos sensibles y costo.

### Escena 2 · 0:25 a 1:00 (35 s) · Afirmación de localidad y perfil de la Mac

**Pantalla:** terminal con `scripts/perfil_maquina.sh` (MacBook Pro 16" 2019, i9-9880H de 8 núcleos y 16 hilos, 32 GiB, Radeon Pro 5500M y UHD 630, sin NPU, OpenVINO ve solo `CPU`). Al lado, el Monitor de Actividad en CPU y Memoria. Cierra con `head -5 datos/incidentes/INC-101.json` y `datos/README.md`, donde se lee que los datos son sintéticos.

**Narración:**

> Mi afirmación es inferencia local, offline-capable: el modelo y el estado no salen de esta Mac, incluso sin Wi-Fi. Hoy es totalmente local; en producción iría a un servidor interno. Mi equipo: i9 de ocho núcleos, 32 gigas, una Radeon que OpenVINO no usa en macOS y sin NPU. Los incidentes son sintéticos. Local no es soberano: imagen, pesos y librerías son de terceros, y salen la descarga inicial y la telemetría de Docker y macOS. Ningún ticket ni log.

**Criterio:** 1 · afirmación precisa, tipo de arquitectura, perfil de CPU, GPU, NPU y RAM, datos sintéticos y análisis crítico de soberanía.

---

## Sección 2 · Diseño y ajuste de hardware (1:00 a 2:30)

### Escena 3 · 1:00 a 1:25 (25 s) · Diagrama y recorrido de INC-101

**Pantalla:** el diagrama mermaid de `docs/SDD.md` > Arquitectura, renderizado en GitHub, con los pasos 1 a 7. El cursor sigue cada flecha.

**Narración:**

> Antes, alguien de guardia abría el log, buscaba la app y el runbook y escribía el diagnóstico a mano. Ahora sigo INC-101: presiono Siguiente, el agente lee el incidente y el log redactado, consulta al modelo en OVMS por 127.0.0.1, guarda dictamen y auditoría, y el caso llega a mi bandeja. Ningún paso de ese recorrido necesita internet.

**Criterio:** 2 · sistema actual y propuesto, y una solicitud recorrida por el diagrama.

### Escena 4 · 1:25 a 1:50 (25 s) · Modelo e hipótesis

**Pantalla:** la model card de Qwen3-4B en Hugging Face (licencia Apache 2.0 y parámetros visibles), **grabada antes de apagar el Wi-Fi**. Luego `docs/RESULTADOS.md` > Benchmark de los dos modelos.

**Narración:**

> Uso Qwen3-4B, licencia Apache 2.0. Busqué el más pequeño que hiciera la tarea, con esta hipótesis: si cambio Qwen3-1.7B por el 4B, acierta la app en más incidentes a cambio de menos velocidad. El 1.7B acertó 6 de 14 apps a 2,9 tokens por segundo; el 4B, 14 de 14 a 1,8. La hipótesis se cumplió.

**Criterio:** 2 · modelo con su model card, el más pequeño que completa la tarea, hipótesis y si se cumplió.

### Escena 5 · 1:50 a 2:10 (20 s) · Conversión a INT4 y lo que se perdió

**Pantalla:** `HARDWARE_PLAN.md` > Modelos y conversión: el comando `optimum-cli export openvino --model "$origen" --task text-generation-with-past --weight-format int4 --sym --group-size 128 --ratio 1.0 "$salida"` (ya ejecutado por `scripts/convertir_modelo.sh`) y la tabla de tamaños (7,52 GiB a 2,13 GiB).

**Narración:**

> Lo convertí con optimum-cli y NNCF a INT4 simétrico, grupos de 128, en un contenedor Linux: OpenVINO 2026 no tiene paquetes para Mac Intel. Pasó de 7,5 a 2,1 gigas. No medí el modelo sin comprimir en esta Mac, así que no sé cuánto se perdió. Ya comprimido, acierta la línea exacta en 12 de 14 casos.

**Criterio:** 2 · precisión y compresión, comando de conversión, tamaño antes y después, qué se perdió y cómo se comprobó (con la prueba no hecha dicha).

### Escena 6 · 2:10 a 2:30 (20 s) · Runtime, dispositivo y memoria

**Pantalla:** `HARDWARE_PLAN.md` > Memoria y latencia y > Alternativa de infraestructura; al lado, `docker stats --no-stream ovms` (solo la columna de memoria).

**Narración:**

> Uso OVMS y no GenAI incrustado, que necesita OpenVINO dentro de mi Python. OVMS corre en Docker, en CPU, solo en 127.0.0.1. Estimé 4,5 gigas en total; OVMS llegó a 3,3. Si no cupiera, iría a un servidor interno con Xeon. La latencia es mi limitación.

**Criterio:** 2 · runtime y dispositivo justificados, estimación de memoria, opción fuera de la Mac, `HARDWARE_PLAN.md` en pantalla.

---

## Sección 3 · Demo del agente (2:30 a 4:30, toma continua)

**Pantalla dividida durante toda la toma:** a la izquierda la terminal (letra de 18 a 20 puntos) y el navegador con el tablero, ventana de al menos 1280 px (HC-10); a la derecha el Monitor de Actividad en CPU y Memoria, con `docker stats ovms` debajo solo para memoria. La toma no se corta desde la escena 7 hasta el final de la escena 13.

### Escena 7 · 2:30 a 3:00 (30 s) · Instalación desde el README en carpeta limpia

**Pantalla:** `~/demo-limpia` con solo el paquete del release y su suma (descargados antes de grabar). Pestaña 1:

```bash
ls
shasum -a 256 -c gestor-ia-incidentes-v1.0.0.zip.sha256
unzip -q gestor-ia-incidentes-v1.0.0.zip && cd gestor-ia-incidentes
ln -s ~/<ruta-del-repo>/modelos modelos     # README, paso 5: el modelo ya convertido
make setup && make datos
```

En cuanto existe el enlace `modelos`, pestaña 2: `make ovms` (no depende de `.venv`, así su carga corre a la vez que `make setup`). El bloque del README con el comando de descarga y conversión se muestra un segundo en el navegador.

**Narración:**

> Desde aquí todo va en una sola toma. El modelo ya está convertido; este es el comando de descarga del README. En una carpeta limpia verifico el paquete con su SHA-256, lo descomprimo, enlazo el modelo, creo el entorno con versiones fijas y cargo los datos sintéticos. En la otra pestaña ya arranca OVMS.

**Criterio:** 3 · instala desde el README en una toma y muestra el comando de descarga. Deja en pantalla la verificación del paquete que pide la sección 5.

### Escena 8 · 3:00 a 3:15 (15 s) · Arranque de OVMS y del tablero

**Pantalla:** pestaña 2 con la respuesta de `/v3/models` que imprime `scripts/iniciar_ovms.sh` al terminar (`qwen3-4b`); `make tablero` y el navegador en `127.0.0.1:8501`. Señalar el panel «Ahora mismo»: Qwen3-4B, INT4, OVMS, CPU, GPU y NPU sin uso.

**Narración:**

> OVMS ya anunció el modelo. Abro el tablero: dice Qwen3-4B, INT4, OVMS y dispositivo CPU. La GPU y la NPU aparecen sin uso, y así debe ser.

**Criterio:** 3 · arranque del agente y dispositivo declarado visible.

### Escena 9 · 3:15 a 4:15 (60 s) · INC-101 con el modelo local

**Pantalla:** modo «Por pasos», botón **Siguiente** sobre INC-101. En el detalle aparecen `leer_incidente`, `revisar_logs` y `proponer_accion`. La CPU sube en el Monitor de Actividad, en el proceso de la máquina virtual de Docker [VERIFICAR EN ENSAYO: nombre exacto del proceso]. Al terminar: «Primer token (TTFT)», tokens/s y latencia del incidente.

**Narración:**

> Elijo el modo por pasos y presiono Siguiente sobre INC-101: error 502 al entrar al Portal RH. Primero el programa, no el modelo, lee el incidente y su log, porque sin ellos no hay diagnóstico; los correos, IPs y tokens ya llegan redactados. Después el modelo decide si pide otra herramienta o propone. Fíjense en el monitor: la CPU sube en la máquina virtual de Docker, donde corre OVMS. El agente tiene cinco herramientas, todas de lectura salvo proponer; aquí el modelo no necesitó buscar en runbooks ni historial. Encontró la línea 62: el certificado TLS del servicio de autenticación expiró. Con eso propone sus pasos [LEER EN PANTALLA: primera acción del dictamen], con severidad Alta y su confianza. Tiempo al primer token [LEER EN PANTALLA], tokens por segundo [LEER EN PANTALLA] y latencia total [LEER EN PANTALLA].

**Criterio:** 3 · tarea principal con el modelo local, uso del dispositivo declarado, latencia en pantalla y qué decide el agente en cada paso.

Si INC-101 tarda más de 60 s, se sigue narrando lo que hace el agente; no se rellena con silencio ni se corta. Referencias medidas: 51,7 y 56,3 s en G-B; 108,0 s p50 en F-10 y 126,5 s en G-C con contenedores ajenos activos (HC-02).

### Escena 10 · 4:15 a 4:30 (15 s) · Revisión humana y resultado final

**Pantalla:** «Bandeja de intervención humana» con INC-101 y el motivo `severidad`; **Aprobar**; en la terminal `cat salidas/INC-101.json`; botón **Ver log** con los pasos y sus tiempos.

**Narración:**

> Como la severidad es Alta, cae en la bandeja humana. Lo apruebo y el dictamen queda en salidas, en JSON. En Ver log están los pasos y sus tiempos. El agente solo propone; la acción la hace una persona.

**Criterio:** 3 · resultado final en archivo, herramientas documentadas y aprobación humana.

---

## Sección 4 · Evidencia y pruebas (4:30 a 6:00, sigue la toma)

### Escena 11 · 4:30 a 4:40 (10 s) · Puertos expuestos

**Pantalla:**

```bash
lsof -nP -iTCP -sTCP:LISTEN
```

Solo deben verse `127.0.0.1:8000` (OVMS, publicado por Docker Desktop [VERIFICAR EN ENSAYO: nombre del proceso]) y `127.0.0.1:8501` (Python). Requiere haber limpiado los puertos ajenos (HC-04).

**Narración:**

> Ahora la evidencia, sin cortar. Este es el equivalente de netstat en Mac: OVMS en 127.0.0.1:8000 y el tablero en 127.0.0.1:8501. Nada en asterisco ni en 0.0.0.0.

**Criterio:** 4 · puertos abiertos y si escuchan en 127.0.0.1 o en 0.0.0.0.

### Escena 12 · 4:40 a 5:05 (25 s) · Wi-Fi apagado, guardia de salida y auditoría

**Pantalla:** apagar el Wi-Fi desde la barra de menú (que se vea el ícono). En la pestaña 1:

```bash
ping -c 1 1.1.1.1                              # debe fallar
.venv/bin/python scripts/cargar_datos.py --reiniciar
```

En el tablero, **Siguiente** otra vez sobre INC-101 [VERIFICAR EN ENSAYO: que el tablero tome INC-101 de nuevo tras `--reiniciar` sin reiniciar Streamlit]. Mientras corre, en la pestaña 1:

```bash
.venv/bin/python scripts/prueba_salida.py      # evento salida_bloqueada a prueba-salida.invalid:443
tail -n 6 logs/audit.jsonl
```

**Narración:**

> Apago el Wi-Fi y el ping a internet falla. Repito el mismo INC-101. Mientras piensa, pruebo la guardia: la app intenta salir a internet y se bloquea antes de resolver el nombre. El bloqueo queda en el log de auditoría, en JSON, una línea por evento y sin secretos.

**Criterio:** 4 · red restringida con el mismo caso de la demo, guardia de salida y log de auditoría en JSON.

### Escena 13 · 5:05 a 6:00 (55 s) · Tabla de pruebas, caso fallido y componentes locales (fin de la toma)

**Pantalla:** mientras corre el INC-101 sin red, `docs/RESULTADOS.md` en el navegador o el editor: Tabla de pruebas (4 categorías y reproducibilidad), Caso fallido y ajuste de cita, y el párrafo de 8 de 12 componentes. Al final, el tablero con el dictamen sin red (Portal RH, línea 62, Alta, `Requiere humano`). **Aquí termina la toma continua.**

**Narración:**

> Mientras termina, mi tabla de pruebas: comportamiento, localidad, hardware y runtime. Con el 4B, 14 de 14 apps, 12 de 14 líneas exactas y 13 de 14 decisiones de revisión correctas. Reproducibilidad: INC-101 tres veces a temperatura cero, tres dictámenes idénticos. Caso fallido: un dictamen que inventaba una causa con la línea 999 pasaba como diagnosticado; el ajuste valida la cita contra las líneas que vio el modelo y ahora va a revisión humana. Ocho de doce componentes son locales en ejecución; los otros cuatro son descargas y telemetría que no ven tickets. No probé logs reales ni carga en paralelo; ese riesgo queda. Y aquí está: el dictamen sin red, igual que con red.

**Criterio:** 4 · dictamen completado sin red, tabla de 4 categorías con reproducibilidad, caso fallido con su ajuste, conteo de componentes locales y qué prueba no se hizo.

Sin red, INC-101 tardó 65,7 s en G-B (TTFT 30,9 s). Si el dictamen no llegó al terminar la narración, se espera en silencio con el tablero a la vista; no se corta.

---

## Sección 5 · Riesgos y entrega (6:00 a 7:30)

### Escena 14 · 6:00 a 6:25 (25 s) · Matriz de riesgos y mitigación con antes y después

**Pantalla:** `RISKS.md` > Matriz de riesgos; luego `docs/RESULTADOS.md` > Mitigación de secretos (tabla sin y con redacción sobre los mismos 14 casos). Opcional: salida de `.venv/bin/python scripts/contar_secretos.py`.

**Narración:**

> El riesgo más probable y grave de la matriz es que un token del log llegue al dictamen. Medí la redacción en los mismos 14 casos: sin ella, 821 secretos en los logs leídos y 13 de 14 dictámenes con secretos; con ella, cero y cero de 14. En INC-111, el token Bearer ya no sale.

**Criterio:** 5 · matriz de riesgos y una mitigación con antes y después en los mismos casos.

### Escena 15 · 6:25 a 6:50 (25 s) · SBOM, políticas y paquete verificado

**Pantalla:** `sbom/python.cdx.json` (74 componentes) y `sbom/ovms.cdx.json` (7.022 componentes); `politicas/bloqueada.yaml` junto a `politicas/ajustable.yaml`; y la línea `gestor-ia-incidentes-v1.0.0.zip: OK` de la escena 7.

**Narración:**

> El SBOM sale de cyclonedx para Python y de syft para la imagen de OVMS. La política es configuración: guardia, redacción, herramientas y rutas viven en bloqueada.yaml y no se cambian desde la app; umbral, modo y modelo son ajustables. Y el paquete se verificó con SHA-256 en carpeta limpia.

**Criterio:** 5 · SBOM, política bloqueada frente a ajustable, paquete verificado con hash e instalado en carpeta limpia.

### Escena 16 · 6:50 a 7:10 (20 s) · `SOVEREIGNTY.md` y decisión de liberación

**Pantalla:** `SOVEREIGNTY.md` > 5. Decisión de liberación y análisis crítico.

**Narración:**

> Lo libero solo como piloto interno con datos sintéticos, por evidencia y no por confianza: la prueba sin red y el antes y después. Lo que impide liberarlo hoy: no lo probé con logs reales, no se integra a un sistema de tickets, el contenedor no tiene la salida bloqueada y en CPU es lento.

**Criterio:** 5 · revisión de soberanía con decisión de liberación, en qué se basa y qué impide liberarlo.

### Escena 17 · 7:10 a 7:30 (20 s) · Cierre

**Pantalla:** `RISKS.md` > 4. Cierre: 2 aprendizajes y 1 limitación, y el enlace al repositorio.

**Narración:**

> Dos aprendizajes: el cuello de botella no fueron los pesos, sino el contexto de 4.096 tokens; y las reglas en código atrapan lo que el prompt no garantiza. Una limitación: la latencia en la CPU de una Mac Intel sin aceleración. El repositorio está en la descripción. Gracias.

**Criterio:** 5 · 2 aprendizajes y 1 limitación.

---

## Presupuesto de la toma continua (escenas 7 a 13)

La toma dura lo que tardan la instalación y los dos INC-101. Estas son las esperas medidas que la definen.

| Paso | Espera medida | Fuente | Cabe en la escena |
| --- | --- | --- | --- |
| `make setup` en carpeta limpia | 35 s (G-C, clon); 57 s la instalación completa desde el ZIP (F-11) | `MEMORY.md` T14 y T15 | Escena 7 (30 s): solo con la caché de pip caliente; si no, la escena crece |
| Carga de OVMS hasta `/v3/models` | no medida | [VERIFICAR EN ENSAYO] | Corre en paralelo con `make setup` |
| INC-101 con Wi-Fi | 51,7 y 56,3 s (G-B); 108,0 s p50 (F-10) y 126,5 s (G-C) con 22 contenedores ajenos | `MEMORY.md` HB-01, HC-02; `docs/RESULTADOS.md` | Escena 9 (60 s): solo con los contenedores ajenos detenidos |
| INC-101 sin red | 65,7 s, TTFT 30,9 s (G-B) | `MEMORY.md` HB-01 | Escenas 12 y 13 (80 s) |

Si en el ensayo la toma pasa de 3:30, primero se detienen los contenedores ajenos y se repite la medición (HC-02). Si aun así no cabe, se recortan las escenas 3 a 6 y 14 a 17, que se graban aparte; nunca la evidencia de la toma.

## Duración de la lectura

Conteo de palabras de la narración (los bloques citados, con cada [LEER EN PANTALLA] contado como tres palabras), a 140 palabras por minuto.

| Sección | Palabras | Lectura a 140 ppm | Tiempo asignado |
| --- | ---: | ---: | ---: |
| 1 | 138 | 0:59 | 1:00 |
| 2 | 217 | 1:33 | 1:30 |
| 3 | 254 | 1:49 | 2:00 |
| 4 | 191 | 1:22 | 1:30 |
| 5 | 209 | 1:30 | 1:30 |
| **Total** | **1009** | **7:12** | **7:30** |

La lectura queda entre 5 y 8 minutos. En las escenas 9 y 13 la narración cubre la espera real del modelo, así que el tiempo de la escena manda sobre la lectura.

La lista de evidencias, la trazabilidad con la rúbrica y la preparación antes de grabar están en [`docs/EVIDENCIAS.md`](EVIDENCIAS.md).
