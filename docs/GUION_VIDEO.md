# Guion del video · Gestor IA de Incidentes (Unidad 5)

Versión final de F-13 (turno T17, 12 de diciembre de 2026), ajustada a la app terminada: pantallas, comandos y cifras salen del repositorio. Es la misma versión que el Claude Doc del canal `video-entregable-5`. T18 (F-14) convierte la «Línea de tiempo de la toma» en `video/acciones.yaml` y usa la «Narración por escena» para la voz.

## Resumen

| Sección | Escenas | Tiempo | Duración | Puntos |
| --- | --- | --- | --- | ---: |
| 1. Problema y afirmación de localidad | 1 y 2 | 0:00 a 1:00 | 1:00 | 15 |
| 2. Diseño y ajuste de hardware | 3 a 6 | 1:00 a 2:30 | 1:30 | 20 |
| 3. Demo del agente (empieza la toma continua) | 7 a 10 | 2:30 a 4:40 | 2:10 | 25 |
| 4. Evidencia y pruebas (la toma termina en la escena 13) | 11 a 13 | 4:40 a 6:00 | 1:20 | 20 |
| 5. Riesgos y entrega | 14 a 17 | 6:00 a 7:30 | 1:30 | 20 |
| **Total** | 17 | | **7:30** | 100 |

- Quedan 30 segundos de margen antes del minuto 8. Lo que pase del minuto 8 no se califica.
- La toma continua va de la escena 7 a la 13 (2:30 a 6:00, 3:30). Las secciones 1, 2 y 5 se graban aparte y se editan.
- Narración: 954 palabras; a 140 palabras por minuto son 6:49 de voz. En la toma, las esperas de la app ocupan el resto (ver «Presupuesto de la toma»).
- En Mac, el Monitor de Actividad hace el papel del Administrador de tareas y `lsof` el de `netstat -ano`. Se dice una vez en voz alta.

## Reglas para leer y grabar

- **Todo lo que se dice se ve en pantalla en ese momento.** Lo que no se lee en pantalla no cuenta como evidencia.
- **Cifras:** todas salen de `docs/RESULTADOS.md`, `HARDWARE_PLAN.md`, `SOVEREIGNTY.md`, `RISKS.md`, `sbom/` o `MEMORY.md`. Las latencias de la toma no se dicen en voz alta: se ven en la caja «Última respuesta» del tablero, así la narración sirve aunque la corrida tarde distinto.
- **Frases fijas:** «inferencia local, offline-capable», nunca «100 % privado». No decir que el contenedor de OVMS no puede salir a internet: usa la red `bridge` de Docker y conserva ruta de salida (ORQ-12). La prueba sin red es con el Wi-Fi apagado.
- **No afirmar** que el agente eligió un runbook en INC-101 (HC-09: el modelo pasa directo a `proponer_accion`) ni usar el porcentaje de `docker stats` como CPU física (HC-11: pasa de 1.600 %). La CPU se muestra en el Monitor de Actividad y `docker stats` solo muestra memoria.
- **Programa, no modelo:** el incidente y su log los precarga el programa antes de la primera llamada al modelo; el modelo decide después si pide otra herramienta o propone.

---

## Sección 1 · Problema y afirmación de localidad (0:00 a 1:00)

### Escena 1 · 0:00 a 0:25 (25 s) · Situación, brecha, impacto y necesidad

**Pantalla:** El tablero en `127.0.0.1:8501`, modo noche, con los 14 incidentes en `Nuevo`. Encima, la tabla del problema de `docs/SDD.md` (Situación, Brecha, Impacto, Necesidad).

**Narración:**

> Coordino el soporte de unas cincuenta aplicaciones web que fallan a diario. Hoy el triage es manual: depende de quién esté de guardia, tarda y asigna mal tickets. Y los logs traen correos, IPs y tokens que no puedo pegar en un chat en la nube. Necesito un primer diagnóstico local, con evidencia y con una persona decidiendo.

**Criterio:** 1 · situación, brecha, impacto y necesidad; la carga pertenece a la máquina local por datos sensibles y costo.

### Escena 2 · 0:25 a 1:00 (35 s) · Afirmación de localidad y perfil de la Mac

**Pantalla:** Terminal en la carpeta del repositorio con `scripts/perfil_maquina.sh` (imprime y guarda `salidas/perfil_maquina.json`: MacBookPro16,1, i9-9880H de 8 núcleos y 16 hilos, 32 GiB, Radeon Pro 5500M y UHD 630, `npu: ninguna`). Al lado, el Monitor de Actividad en CPU y Memoria. Cierra con `head -5 datos/incidentes/INC-101.json` y la primera línea de `datos/README.md` («100 % sintéticos»).

**Narración:**

> Mi afirmación es inferencia local, offline-capable: el modelo y el estado no salen de esta Mac, incluso sin Wi-Fi. Hoy es totalmente local; en producción iría a un servidor interno. Mi equipo: i9 de ocho núcleos, 32 gigas, una Radeon que OpenVINO no usa en macOS y sin NPU. Los incidentes son sintéticos. Local no es soberano: imagen, pesos y librerías son de terceros, y salen la descarga inicial y la telemetría de Docker y macOS. Ningún ticket ni log.

**Criterio:** 1 · afirmación precisa, tipo de arquitectura, perfil de CPU, GPU, NPU y RAM, datos sintéticos y análisis crítico de soberanía.

## Sección 2 · Diseño y ajuste de hardware (1:00 a 2:30)

### Escena 3 · 1:00 a 1:25 (25 s) · Diagrama y recorrido de INC-101

**Pantalla:** El diagrama mermaid de `docs/SDD.md` > Arquitectura, renderizado en GitHub, con los pasos 1 a 7. El cursor sigue cada flecha.

**Narración:**

> Antes, alguien de guardia abría el log, buscaba la app y escribía el diagnóstico a mano. Ahora sigo INC-101: presiono Siguiente, el programa carga el incidente y su log redactado, el agente consulta al modelo en OVMS por 127.0.0.1, guarda dictamen y auditoría, y el caso llega a mi bandeja. Nada de ese recorrido necesita internet.

**Criterio:** 2 · sistema actual y propuesto, y una solicitud recorrida por el diagrama.

### Escena 4 · 1:25 a 1:50 (25 s) · Modelo e hipótesis

**Pantalla:** La model card de Qwen3-4B en Hugging Face (licencia Apache 2.0 y parámetros visibles), **grabada con el Wi-Fi encendido**. Luego `docs/RESULTADOS.md` > Benchmark de los dos modelos.

**Narración:**

> Uso Qwen3-4B, licencia Apache 2.0. Busqué el más pequeño que hiciera la tarea, con esta hipótesis: si cambio Qwen3-1.7B por el 4B, acierta la app en más incidentes a cambio de menos velocidad. El 1.7B acertó 6 de 14 apps a 2,9 tokens por segundo; el 4B, 14 de 14 a 1,8. La hipótesis se cumplió.

**Criterio:** 2 · modelo con su model card, el más pequeño que completa la tarea, hipótesis y si se cumplió.

### Escena 5 · 1:50 a 2:10 (20 s) · Conversión a INT4 y lo que se perdió

**Pantalla:** `HARDWARE_PLAN.md` > Modelos y conversión: el comando `optimum-cli export openvino --model "$origen" --task text-generation-with-past --weight-format int4 --sym --group-size 128 --ratio 1.0 "$salida"` (lo ejecuta `scripts/convertir_modelo.sh`) y la tabla de tamaños (7,52 GiB a 2,13 GiB).

**Narración:**

> Convertí con optimum-cli y NNCF a INT4 simétrico, grupos de 128, en Docker, porque no hay paquete para Mac Intel. Pasó de 7,5 a 2,1 gigas. No medí el original, así que no sé cuánto se perdió; comprimido, acierta la línea exacta en 12 de 14.

**Criterio:** 2 · precisión y compresión, comando de conversión, tamaño antes y después, qué se perdió y cómo se comprobó (con la prueba no hecha dicha).

### Escena 6 · 2:10 a 2:30 (20 s) · Runtime, dispositivo y memoria

**Pantalla:** `HARDWARE_PLAN.md` > Memoria y latencia (presupuesto de ~4,5 GB, caché KV de 576 MiB, pico de OVMS de 3,27 GiB en F-10) y > Alternativa de infraestructura.

**Narración:**

> Uso OVMS y no GenAI incrustado, que necesita OpenVINO dentro de mi Python. OVMS corre en Docker, en CPU, solo en 127.0.0.1. Estimé 4,5 gigas en total; OVMS llegó a 3,3. Si no cupiera, iría a un servidor interno con Xeon. Mi limitación es la latencia.

**Criterio:** 2 · runtime y dispositivo justificados, estimación de memoria, opción fuera de la Mac, `HARDWARE_PLAN.md` en pantalla.

---

## Sección 3 · Demo del agente (2:30 a 4:40, toma continua)

**Pantalla dividida durante toda la toma:** a la izquierda la terminal (pestañas 1 y 2, letra de 18 a 20 puntos) y el navegador con el tablero, ventana de al menos 1280 px (HC-10); a la derecha el Monitor de Actividad en CPU y Memoria y, debajo, la terminal 3 con `docker stats ovms` solo para memoria. La toma no se corta desde la escena 7 hasta el final de la escena 13.

### Escena 7 · 2:30 a 3:12 (42 s) · Instalación desde el README en carpeta limpia

**Pantalla:** `~/demo-limpia` con solo `gestor-ia-incidentes-v1.0.0.zip` y su `.sha256`, descargados antes de grabar. Pestaña 1: `ls`, `shasum`, `unzip` y `make setup && make datos`. Pestaña 2: enlace al modelo con la variable `REPO` (definida fuera de cámara, así no se ve la ruta personal), `scripts/perfil_maquina.sh` (para que el panel «La máquina» muestre la GPU real y no «Sin GPU») y `make ovms`, que no depende de `.venv` y carga mientras corre `make setup`. El README del repositorio en GitHub, paso 5, se muestra unos segundos.

**Narración:**

> Desde aquí, una sola toma sin cortes. Carpeta limpia: el paquete y su suma. Verifico el SHA-256, descomprimo, instalo con versiones fijas y cargo los datos sintéticos. En otra pestaña enlazo el modelo convertido, guardo el perfil y arranco OVMS. El modelo no se descarga en la toma: este es el comando de descarga y conversión, paso cinco del README. Mientras termina la instalación, OVMS carga el modelo en la CPU.

**Criterio:** 3 · instala desde el README en una toma y muestra el comando de descarga. Deja en pantalla la verificación del paquete que pide la sección 5.

### Escena 8 · 3:12 a 3:22 (10 s) · Arranque de OVMS y del tablero

**Pantalla:** Pestaña 2 con la respuesta de `/v3/models` que imprime `scripts/iniciar_ovms.sh` (`"id": "qwen3-4b"`). Terminal 3, a la derecha: `docker stats ovms` solo con nombre y memoria. Pestaña 1: `make tablero`. Navegador en `http://127.0.0.1:8501`: barra lateral con «¿Dónde corre el modelo?» (OpenVINO Model Server 2026.5.0, `qwen3-4b`, INT4, CPU, `127.0.0.1:8000`), «Lo que ve OpenVINO» (`['CPU']`) y «La máquina» (NPU: No disponible).

**Narración:**

> OVMS ya anunció qwen3-4b. Tablero: Qwen3-4B en INT4, en OVMS, sobre CPU. OpenVINO solo ve la CPU; no hay NPU.

**Criterio:** 3 · arranque del agente y dispositivo declarado visible.

### Escena 9 · 3:22 a 4:29 (67 s) · INC-101 con el modelo local

**Pantalla:** «Modo del agente» en «Por pasos» (valor de `politicas/ajustable.yaml`) y botón **Siguiente**, que toma el primer incidente `Nuevo`: INC-101. En «Detalle del incidente» aparecen «Herramientas que usó el agente, en orden» (`leer_incidente`, `revisar_logs`, `proponer_accion`), luego «Diagnóstico», «Evidencia citada: línea 62 del log» y «Acción propuesta». La CPU sube en el Monitor de Actividad, en el proceso de la máquina virtual de Docker. Al terminar, la caja «Última respuesta» muestra «Tiempo total», «Primer token (TTFT)» y «Velocidad» de esta corrida.

**Narración:**

> Modo por pasos. Presiono Siguiente y toma INC-101, el primero de la cola: error 502 en el Portal RH. Primero el programa, no el modelo, carga el incidente y su log, porque sin ellos no hay diagnóstico. Los correos, IPs y tokens ya llegan redactados. Fíjense en el Monitor de Actividad: la CPU sube en la máquina virtual de Docker, donde corre OVMS. La GPU no participa. Luego el modelo decide si pide otra herramienta o propone. Tiene cinco, todas de lectura salvo la que propone; en las corridas medidas propone directo, sin buscar en runbooks ni en el historial. Encontró la línea 62: venció el certificado TLS del servicio de autenticación. Severidad Alta. En Última respuesta quedan tiempo, primer token y velocidad.

**Criterio:** 3 · tarea principal con el modelo local, uso del dispositivo declarado, latencia en pantalla y qué decide el agente en cada paso.

La línea de tiempo supone 56 s para el dictamen (G-B: 51,7 y 56,3 s). Si tarda más, la acción espera al dictamen y la última frase se dice cuando aparece; no se corta ni se rellena. El agente toma INC-101 porque la cola se ordena por id.

### Escena 10 · 4:29 a 4:40 (11 s) · Revisión humana y resultado final

**Pantalla:** «Bandeja de intervención humana» con INC-101 («Requiere intervención», motivo severidad alta) y botón **Aprobar**. En la pestaña 2, `cat salidas/INC-101.json` con la decisión, el revisor y la hora.

**Narración:**

> Severidad Alta: cae en la bandeja humana. Lo apruebo y el dictamen queda en salidas, en JSON. El agente propone; decide una persona.

**Criterio:** 3 · resultado final en archivo, herramientas documentadas (lista en el detalle) y aprobación humana.

## Sección 4 · Evidencia y pruebas (4:40 a 6:00, sigue la toma)

### Escena 11 · 4:40 a 4:50 (10 s) · Wi-Fi apagado y la misma tarea sin red

**Pantalla:** Pestaña 2: `networksetup -setairportpower en0 off` y el ícono de Wi-Fi apagado en la barra de menú; `ping -c 1 -t 2 1.1.1.1` falla y `scripts/cargar_datos.py --reiniciar` deja otra vez los 14 incidentes en `Nuevo`. En el tablero, **Siguiente**: toma INC-101 de nuevo.

**Narración:**

> Ahora la evidencia, sin cortar. Apago el Wi-Fi; el ping a internet falla. Reinicio la base y repito el mismo INC-101 sin red.

**Criterio:** 4 · red restringida con el mismo caso de la demo.

### Escena 12 · 4:50 a 5:16 (26 s) · Puertos, guardia de salida y auditoría

**Pantalla:** Mientras corre INC-101 sin red, en la pestaña 2: `lsof -nP -iTCP -sTCP:LISTEN` (solo `127.0.0.1:8000` y `127.0.0.1:8501`; requiere haber limpiado los puertos ajenos, HC-04), `.venv/bin/python scripts/prueba_salida.py` (imprime el evento `salida_bloqueada` a `prueba-salida.invalid:443`) y `tail -n 3 logs/audit.jsonl`.

**Narración:**

> Mientras piensa, los puertos con lsof, el netstat de Mac: OVMS y el tablero escuchan solo en 127.0.0.1, puertos 8000 y 8501. Pruebo la guardia: la app intenta salir a internet y se bloquea antes de resolver el nombre. El bloqueo queda en el log de auditoría, en JSON, una línea por evento y sin secretos.

**Criterio:** 4 · puertos abiertos y si escuchan en 127.0.0.1 o en 0.0.0.0, guardia de salida y log de auditoría en JSON.

### Escena 13 · 5:16 a 6:00 (44 s) · Tabla de pruebas, caso fallido y componentes locales (fin de la toma)

**Pantalla:** Pestaña del navegador con `docs/RESULTADOS.md` en GitHub, **abierta antes de la toma** (con el Wi-Fi apagado no carga de nuevo; desplazarse sí funciona): Tabla de pruebas (4 categorías y la fila de reproducibilidad), Caso fallido y ajuste de cita, y el párrafo de 8 de 12 componentes. Al final, el tablero con el dictamen sin red (Portal RH, línea 62, Alta, «Requiere intervención»). **Aquí termina la toma continua.**

**Narración:**

> Tabla de pruebas en cuatro categorías: comportamiento, localidad, hardware y runtime. Con el 4B, 14 de 14 apps, 12 de 14 líneas exactas y 13 de 14 decisiones de revisión correctas. INC-101 tres veces a temperatura cero: tres dictámenes idénticos. Caso fallido: un dictamen con una línea 999 inventada pasaba como diagnosticado; ahora se valida la cita y va a revisión humana. Ocho de doce componentes son locales; los otros cuatro son descargas y telemetría que no ven tickets. No probé logs reales ni carga en paralelo. Y aquí está el dictamen sin red: Portal RH, línea 62, igual que con red.

**Criterio:** 4 · dictamen completado sin red, tabla de 4 categorías con reproducibilidad, caso fallido con su ajuste, conteo de componentes locales y qué prueba no se hizo.

La línea de tiempo supone 66 s para el dictamen sin red (G-B: 65,7 s, TTFT 30,9 s), así que llega en el segundo 3:24 de la toma. Si no ha llegado al terminar la narración, se espera en silencio con el tablero a la vista y la última frase se dice cuando aparece.

---

## Sección 5 · Riesgos y entrega (6:00 a 7:30)

### Escena 14 · 6:00 a 6:25 (25 s) · Matriz de riesgos y mitigación con antes y después

**Pantalla:** `RISKS.md` > 1. Matriz de riesgos; luego `docs/RESULTADOS.md` > Mitigación de secretos (sin y con redacción sobre los mismos 14 casos). Opcional: salida de `.venv/bin/python scripts/contar_secretos.py`.

**Narración:**

> El riesgo más probable y grave de la matriz es que un token del log llegue al dictamen. Medí la redacción en los mismos 14 casos: sin ella, 821 secretos en los logs leídos y 13 de 14 dictámenes con secretos; con ella, cero y cero de 14. En INC-111, el token Bearer ya no sale.

**Criterio:** 5 · matriz de riesgos y una mitigación con antes y después en los mismos casos.

### Escena 15 · 6:25 a 6:50 (25 s) · SBOM, políticas y paquete verificado

**Pantalla:** `sbom/python.cdx.json` (74 componentes) y `sbom/ovms.cdx.json` (7.022 componentes); `politicas/bloqueada.yaml` junto a `politicas/ajustable.yaml`; y la línea `gestor-ia-incidentes-v1.0.0.zip: OK` capturada en la escena 7.

**Narración:**

> El SBOM sale de cyclonedx para Python y de syft para la imagen de OVMS. La política es configuración: guardia, redacción, herramientas y rutas viven en bloqueada.yaml y no se cambian desde la app; umbral, modo y modelo son ajustables. El paquete se verificó con SHA-256 en carpeta limpia.

**Criterio:** 5 · SBOM, política bloqueada frente a ajustable, paquete verificado con hash e instalado en carpeta limpia.

### Escena 16 · 6:50 a 7:10 (20 s) · `SOVEREIGNTY.md` y decisión de liberación

**Pantalla:** `SOVEREIGNTY.md` > 5. Decisión de liberación y análisis crítico.

**Narración:**

> Lo libero solo como piloto interno con datos sintéticos, por evidencia y no por confianza: la prueba sin red y el antes y después. Lo que falta para liberarlo: logs reales, integración con tickets, bloquear la salida del contenedor y más velocidad que la CPU.

**Criterio:** 5 · revisión de soberanía con decisión de liberación, en qué se basa y qué impide liberarlo.

### Escena 17 · 7:10 a 7:30 (20 s) · Cierre

**Pantalla:** `RISKS.md` > 4. Cierre: 2 aprendizajes y 1 limitación, y el enlace al repositorio.

**Narración:**

> Dos aprendizajes: el cuello de botella no fueron los pesos, sino el contexto de 4.096 tokens; y las reglas en código atrapan lo que el prompt no garantiza. Una limitación: la latencia en CPU, sin aceleración. El repositorio está en la descripción. Gracias.

**Criterio:** 5 · 2 aprendizajes y 1 limitación.

## Presupuesto de la toma continua (escenas 7 a 13)

La toma dura lo que tardan la instalación y los dos INC-101. Las acciones fijas suman unos 88 s; el resto son las dos inferencias. Con las esperas de G-B la toma dura 3:30; cada segundo de más en una inferencia alarga la toma lo mismo.

| Paso | Espera medida | Fuente | En la línea de tiempo |
| --- | --- | --- | --- |
| `make setup` en carpeta limpia | 35 s en un clon (G-C); 57 s la instalación completa desde el ZIP, con `make check` incluido (F-11) | `MEMORY.md` T14 y T15 | 0:03 a 0:39, con la caché de pip caliente |
| `make datos` | no medido por separado (es la carga de 50 apps y 14 incidentes en SQLite) | `scripts/cargar_datos.py` | 0:39 a 0:41 |
| Carga de OVMS hasta `/v3/models` | no medida | Por verificar en la Mac | En paralelo a `make setup`, de 0:12 a 0:42; si no termina, la escena 8 espera |
| INC-101 con Wi-Fi | 51,7 y 56,3 s (G-B); 89,9 y 77,9 s (T08); 108,0 s p50 (F-10), 94,3 a 133,1 s (reproducibilidad) y 126,5 s (G-C) | `MEMORY.md` HB-01, T08, HC-02; `docs/RESULTADOS.md` | 56 s, de 0:52 a 1:48 |
| INC-101 sin red | 65,7 s, TTFT 30,9 s (G-B) | `MEMORY.md` HB-01 | 66 s, de 2:18 a 3:24 |

- **Tope:** la toma puede crecer hasta 3:50 sin pasar de 7:50 en total (las secciones 1, 2 y 5 suman 4:00). Si el ensayo pasa de 3:50, primero se detienen los contenedores ajenos y se repite (HC-02); si aun así no cabe, se quita la frase de los componentes locales de la escena 13 (está en `docs/EVIDENCIAS.md`) y se recortan las pausas de las secciones 2 y 5, nunca la evidencia de la toma.
- Si Rodolfo hace un ensayo cronometrado, sus tiempos reemplazan los de esta tabla y los de la línea de tiempo.

## Línea de tiempo de la toma

Una fila por acción de las escenas 7 a 13. «t» cuenta desde el arranque de la toma; «Video» es el minuto en el video final (t + 2:30). Tipos: `terminal`, `navegador`, `red`, `espera`. Las filas de `espera` terminan cuando se cumple la condición escrita, no a un segundo fijo; si una espera se alarga, todo lo que sigue se recorre lo mismo. «Se dice» es el fragmento de la narración que empieza en esa fila (— si no empieza ninguno).

Antes de la toma: pestañas 1 y 2 de la terminal en `~/demo-limpia` con `export REPO=<ruta del repositorio>` en la pestaña 2; terminal 3 vacía a la derecha; navegador con las pestañas «README» y «RESULTADOS» del repositorio en GitHub ya cargadas; Monitor de Actividad abierto en CPU.

Con `video/grabar.py` (F-14) cambian dos cosas respecto a las filas: las pestañas «README» y «RESULTADOS» son copias locales renderizadas de los archivos del repositorio, no GitHub, y `make setup` instala desde ruedas descargadas antes (`video/salida/ruedas`), sin consultar PyPI.

**Ensayo medido (T18):** la toma duró 6:11, no 3:30, porque los dos INC-101 tardaron 165,8 y 81,6 s. Con las escenas externas en 4:00 el video daría 10:11, fuera del máximo de 8:00. Se resuelve en el montaje con `--acelerar 8` (D-11): solo las esperas del dictamen van a 8x, con un rótulo que dice la duración real; la toma queda en 3:51 y el video en 7:51. Falta confirmar con el profesor que cuenta como una sola toma.

| t | Video | Escena | Tipo | Acción exacta | Se dice |
| --- | --- | ---: | --- | --- | --- |
| 0:00 | 2:30 | 7 | `terminal` | Pestaña 1, en `~/demo-limpia`: `ls` | Desde aquí, una sola toma sin cortes. |
| 0:03 | 2:33 | 7 | `terminal` | Pestaña 1: `shasum -a 256 -c gestor-ia-incidentes-v1.0.0.zip.sha256 && unzip -q gestor-ia-incidentes-v1.0.0.zip && cd gestor-ia-incidentes && make setup && make datos` (la primera línea impresa debe ser `gestor-ia-incidentes-v1.0.0.zip: OK`) | Carpeta limpia: el paquete y su suma. Verifico el SHA-256, descomprimo, instalo con versiones fijas y cargo los datos sintéticos. |
| 0:12 | 2:42 | 7 | `terminal` | Pestaña 2, en `~/demo-limpia`: `cd gestor-ia-incidentes && ln -s "$REPO/modelos" modelos && scripts/perfil_maquina.sh && make ovms` | En otra pestaña enlazo el modelo convertido, guardo el perfil y arranco OVMS. |
| 0:18 | 2:48 | 7 | `navegador` | Pestaña «README» (repositorio en GitHub, abierta antes de la toma): bajar a «5. Descargar OVMS y convertir el modelo» | El modelo no se descarga en la toma: este es el comando de descarga y conversión, paso cinco del README. |
| 0:27 | 2:57 | 7 | `espera` | Volver a la pestaña 1 y esperar a que `make datos` imprima `incidentes en Nuevo: 14` (35 s de `make setup` en G-C) | Mientras termina la instalación, OVMS carga el modelo en la CPU. |
| 0:42 | 3:12 | 8 | `terminal` | Pestaña 2: confirmar que `make ovms` imprimió el JSON de `/v3/models` con `"id": "qwen3-4b"` (si no, esperar). Terminal 3, a la derecha: `docker stats ovms --format "table {{.Name}}\t{{.MemUsage}}"` | OVMS ya anunció qwen3-4b. |
| 0:44 | 3:14 | 8 | `terminal` | Pestaña 1: `make tablero` | Tablero: Qwen3-4B en INT4, en OVMS, sobre CPU. OpenVINO solo ve la CPU; no hay NPU. |
| 0:46 | 3:16 | 8 | `navegador` | Pestaña nueva: `http://127.0.0.1:8501`; señalar «¿Dónde corre el modelo?», «Lo que ve OpenVINO» y «La máquina» | — |
| 0:52 | 3:22 | 9 | `navegador` | Confirmar «Modo del agente: Por pasos» y presionar **Siguiente** | Modo por pasos. Presiono Siguiente y toma INC-101, el primero de la cola: error 502 en el Portal RH. |
| 1:01 | 3:31 | 9 | `espera` | Esperar el dictamen de INC-101; en «Detalle del incidente» se ven las herramientas en orden | Primero el programa, no el modelo, carga el incidente y su log, porque sin ellos no hay diagnóstico. Los correos, IPs y tokens ya llegan redactados. |
| 1:13 | 3:43 | 9 | `espera` | Señalar el Monitor de Actividad (CPU) y la memoria de `docker stats` | Fíjense en el Monitor de Actividad: la CPU sube en la máquina virtual de Docker, donde corre OVMS. La GPU no participa. |
| 1:24 | 3:54 | 9 | `espera` | Seguir esperando el dictamen | Luego el modelo decide si pide otra herramienta o propone. Tiene cinco, todas de lectura salvo la que propone; en las corridas medidas propone directo, sin buscar en runbooks ni en el historial. |
| 1:48 | 4:18 | 9 | `navegador` | Cuando aparece «Evidencia citada: línea 62 del log»: señalar «Diagnóstico», «Acción propuesta» y la caja «Última respuesta» | Encontró la línea 62: venció el certificado TLS del servicio de autenticación. Severidad Alta. En Última respuesta quedan tiempo, primer token y velocidad. |
| 1:59 | 4:29 | 10 | `navegador` | «Bandeja de intervención humana», tarjeta de INC-101: **Aprobar** | Severidad Alta: cae en la bandeja humana. Lo apruebo y el dictamen queda en salidas, en JSON. El agente propone; decide una persona. |
| 2:02 | 4:32 | 10 | `terminal` | Pestaña 2: `cat salidas/INC-101.json` | — |
| 2:10 | 4:40 | 11 | `red` | Pestaña 2: `networksetup -setairportpower en0 off`; señalar el ícono de Wi-Fi en la barra de menú | Ahora la evidencia, sin cortar. Apago el Wi-Fi; el ping a internet falla. Reinicio la base y repito el mismo INC-101 sin red. |
| 2:13 | 4:43 | 11 | `terminal` | Pestaña 2: `ping -c 1 -t 2 1.1.1.1; .venv/bin/python scripts/cargar_datos.py --reiniciar` | — |
| 2:18 | 4:48 | 11 | `navegador` | Tablero: **Siguiente** (toma INC-101 otra vez) | — |
| 2:20 | 4:50 | 12 | `terminal` | Pestaña 2: `lsof -nP -iTCP -sTCP:LISTEN` | Mientras piensa, los puertos con lsof, el netstat de Mac: OVMS y el tablero escuchan solo en 127.0.0.1, puertos 8000 y 8501. |
| 2:30 | 5:00 | 12 | `terminal` | Pestaña 2: `.venv/bin/python scripts/prueba_salida.py` | Pruebo la guardia: la app intenta salir a internet y se bloquea antes de resolver el nombre. |
| 2:38 | 5:08 | 12 | `terminal` | Pestaña 2: `tail -n 3 logs/audit.jsonl` | El bloqueo queda en el log de auditoría, en JSON, una línea por evento y sin secretos. |
| 2:46 | 5:16 | 13 | `navegador` | Pestaña «RESULTADOS» (abierta antes de la toma): «Tabla de pruebas» | Tabla de pruebas en cuatro categorías: comportamiento, localidad, hardware y runtime. Con el 4B, 14 de 14 apps, 12 de 14 líneas exactas y 13 de 14 decisiones de revisión correctas. |
| 3:00 | 5:30 | 13 | `navegador` | Señalar la fila «Reproducibilidad» | INC-101 tres veces a temperatura cero: tres dictámenes idénticos. |
| 3:04 | 5:34 | 13 | `navegador` | Bajar a «Caso fallido y ajuste de cita» | Caso fallido: un dictamen con una línea 999 inventada pasaba como diagnosticado; ahora se valida la cita y va a revisión humana. |
| 3:13 | 5:43 | 13 | `navegador` | Subir al párrafo de 8 de 12 componentes, debajo de la tabla | Ocho de doce componentes son locales; los otros cuatro son descargas y telemetría que no ven tickets. No probé logs reales ni carga en paralelo. |
| 3:20 | 5:50 | 13 | `espera` | Volver a la pestaña del tablero y esperar el dictamen sin red | — |
| 3:24 | 5:54 | 13 | `navegador` | Cuando aparece el dictamen: señalar Portal RH, línea 62, Alta y «Requiere intervención» | Y aquí está el dictamen sin red: Portal RH, línea 62, igual que con red. |
| 3:30 | 6:00 | 13 | `espera` | Fin de la toma (3:30) | — |

Después de la toma, fuera de cámara: `networksetup -setairportpower en0 on`.

## Narración por escena

Texto exacto que se dice en cada escena, para grabarlo o generarlo con voz sintética. Palabras contadas por espacios; lectura a 140 palabras por minuto. En las escenas de la toma, los fragmentos van en el orden de la línea de tiempo.

### Escena 1 · 0:00 · 25 s · 58 palabras (0:25 de lectura)

Coordino el soporte de unas cincuenta aplicaciones web que fallan a diario. Hoy el triage es manual: depende de quién esté de guardia, tarda y asigna mal tickets. Y los logs traen correos, IPs y tokens que no puedo pegar en un chat en la nube. Necesito un primer diagnóstico local, con evidencia y con una persona decidiendo.

### Escena 2 · 0:25 · 35 s · 80 palabras (0:34 de lectura)

Mi afirmación es inferencia local, offline-capable: el modelo y el estado no salen de esta Mac, incluso sin Wi-Fi. Hoy es totalmente local; en producción iría a un servidor interno. Mi equipo: i9 de ocho núcleos, 32 gigas, una Radeon que OpenVINO no usa en macOS y sin NPU. Los incidentes son sintéticos. Local no es soberano: imagen, pesos y librerías son de terceros, y salen la descarga inicial y la telemetría de Docker y macOS. Ningún ticket ni log.

### Escena 3 · 1:00 · 25 s · 56 palabras (0:24 de lectura)

Antes, alguien de guardia abría el log, buscaba la app y escribía el diagnóstico a mano. Ahora sigo INC-101: presiono Siguiente, el programa carga el incidente y su log redactado, el agente consulta al modelo en OVMS por 127.0.0.1, guarda dictamen y auditoría, y el caso llega a mi bandeja. Nada de ese recorrido necesita internet.

### Escena 4 · 1:25 · 25 s · 56 palabras (0:24 de lectura)

Uso Qwen3-4B, licencia Apache 2.0. Busqué el más pequeño que hiciera la tarea, con esta hipótesis: si cambio Qwen3-1.7B por el 4B, acierta la app en más incidentes a cambio de menos velocidad. El 1.7B acertó 6 de 14 apps a 2,9 tokens por segundo; el 4B, 14 de 14 a 1,8. La hipótesis se cumplió.

### Escena 5 · 1:50 · 20 s · 46 palabras (0:20 de lectura)

Convertí con optimum-cli y NNCF a INT4 simétrico, grupos de 128, en Docker, porque no hay paquete para Mac Intel. Pasó de 7,5 a 2,1 gigas. No medí el original, así que no sé cuánto se perdió; comprimido, acierta la línea exacta en 12 de 14.

### Escena 6 · 2:10 · 20 s · 46 palabras (0:20 de lectura)

Uso OVMS y no GenAI incrustado, que necesita OpenVINO dentro de mi Python. OVMS corre en Docker, en CPU, solo en 127.0.0.1. Estimé 4,5 gigas en total; OVMS llegó a 3,3. Si no cupiera, iría a un servidor interno con Xeon. Mi limitación es la latencia.

### Escena 7 · 2:30 · 42 s · 72 palabras (0:31 de lectura)

- t 0:00 (video 2:30): Desde aquí, una sola toma sin cortes.
- t 0:03 (video 2:33): Carpeta limpia: el paquete y su suma. Verifico el SHA-256, descomprimo, instalo con versiones fijas y cargo los datos sintéticos.
- t 0:12 (video 2:42): En otra pestaña enlazo el modelo convertido, guardo el perfil y arranco OVMS.
- t 0:18 (video 2:48): El modelo no se descarga en la toma: este es el comando de descarga y conversión, paso cinco del README.
- t 0:27 (video 2:57): Mientras termina la instalación, OVMS carga el modelo en la CPU.

### Escena 8 · 3:12 · 10 s · 20 palabras (0:09 de lectura)

- t 0:42 (video 3:12): OVMS ya anunció qwen3-4b.
- t 0:44 (video 3:14): Tablero: Qwen3-4B en INT4, en OVMS, sobre CPU. OpenVINO solo ve la CPU; no hay NPU.

### Escena 9 · 3:22 · 67 s · 123 palabras (0:53 de lectura)

- t 0:52 (video 3:22): Modo por pasos. Presiono Siguiente y toma INC-101, el primero de la cola: error 502 en el Portal RH.
- t 1:01 (video 3:31): Primero el programa, no el modelo, carga el incidente y su log, porque sin ellos no hay diagnóstico. Los correos, IPs y tokens ya llegan redactados.
- t 1:13 (video 3:43): Fíjense en el Monitor de Actividad: la CPU sube en la máquina virtual de Docker, donde corre OVMS. La GPU no participa.
- t 1:24 (video 3:54): Luego el modelo decide si pide otra herramienta o propone. Tiene cinco, todas de lectura salvo la que propone; en las corridas medidas propone directo, sin buscar en runbooks ni en el historial.
- t 1:48 (video 4:18): Encontró la línea 62: venció el certificado TLS del servicio de autenticación. Severidad Alta. En Última respuesta quedan tiempo, primer token y velocidad.

### Escena 10 · 4:29 · 11 s · 23 palabras (0:10 de lectura)

- t 1:59 (video 4:29): Severidad Alta: cae en la bandeja humana. Lo apruebo y el dictamen queda en salidas, en JSON. El agente propone; decide una persona.

### Escena 11 · 4:40 · 10 s · 23 palabras (0:10 de lectura)

- t 2:10 (video 4:40): Ahora la evidencia, sin cortar. Apago el Wi-Fi; el ping a internet falla. Reinicio la base y repito el mismo INC-101 sin red.

### Escena 12 · 4:50 · 26 s · 56 palabras (0:24 de lectura)

- t 2:20 (video 4:50): Mientras piensa, los puertos con lsof, el netstat de Mac: OVMS y el tablero escuchan solo en 127.0.0.1, puertos 8000 y 8501.
- t 2:30 (video 5:00): Pruebo la guardia: la app intenta salir a internet y se bloquea antes de resolver el nombre.
- t 2:38 (video 5:08): El bloqueo queda en el log de auditoría, en JSON, una línea por evento y sin secretos.

### Escena 13 · 5:16 · 44 s · 102 palabras (0:44 de lectura)

- t 2:46 (video 5:16): Tabla de pruebas en cuatro categorías: comportamiento, localidad, hardware y runtime. Con el 4B, 14 de 14 apps, 12 de 14 líneas exactas y 13 de 14 decisiones de revisión correctas.
- t 3:00 (video 5:30): INC-101 tres veces a temperatura cero: tres dictámenes idénticos.
- t 3:04 (video 5:34): Caso fallido: un dictamen con una línea 999 inventada pasaba como diagnosticado; ahora se valida la cita y va a revisión humana.
- t 3:13 (video 5:43): Ocho de doce componentes son locales; los otros cuatro son descargas y telemetría que no ven tickets. No probé logs reales ni carga en paralelo.
- t 3:24 (video 5:54): Y aquí está el dictamen sin red: Portal RH, línea 62, igual que con red.

### Escena 14 · 6:00 · 25 s · 56 palabras (0:24 de lectura)

El riesgo más probable y grave de la matriz es que un token del log llegue al dictamen. Medí la redacción en los mismos 14 casos: sin ella, 821 secretos en los logs leídos y 13 de 14 dictámenes con secretos; con ella, cero y cero de 14. En INC-111, el token Bearer ya no sale.

### Escena 15 · 6:25 · 25 s · 49 palabras (0:21 de lectura)

El SBOM sale de cyclonedx para Python y de syft para la imagen de OVMS. La política es configuración: guardia, redacción, herramientas y rutas viven en bloqueada.yaml y no se cambian desde la app; umbral, modo y modelo son ajustables. El paquete se verificó con SHA-256 en carpeta limpia.

### Escena 16 · 6:50 · 20 s · 45 palabras (0:19 de lectura)

Lo libero solo como piloto interno con datos sintéticos, por evidencia y no por confianza: la prueba sin red y el antes y después. Lo que falta para liberarlo: logs reales, integración con tickets, bloquear la salida del contenedor y más velocidad que la CPU.

### Escena 17 · 7:10 · 20 s · 43 palabras (0:18 de lectura)

Dos aprendizajes: el cuello de botella no fueron los pesos, sino el contexto de 4.096 tokens; y las reglas en código atrapan lo que el prompt no garantiza. Una limitación: la latencia en CPU, sin aceleración. El repositorio está en la descripción. Gracias.

## Duración de la lectura

| Sección | Palabras | Lectura a 140 ppm | Tiempo asignado |
| --- | ---: | ---: | ---: |
| 1 | 138 | 0:59 | 1:00 |
| 2 | 204 | 1:27 | 1:30 |
| 3 | 238 | 1:42 | 2:10 |
| 4 | 181 | 1:18 | 1:20 |
| 5 | 193 | 1:23 | 1:30 |
| **Total** | **954** | **6:49** | **7:30** |

Cada escena cabe en su tiempo a 140 ppm (ver el conteo por escena arriba). En las escenas 9 y 13 la narración deja huecos para la espera real del modelo.

## Por verificar en el ensayo

Detalles que solo se confirman en la Mac; no cambian la narración. Se anotan en `docs/EVIDENCIAS.md` > 4.

- Tiempo de carga de OVMS hasta `/v3/models` (la escena 8 supone que termina en menos de 30 s, mientras corre `make setup`).
- Tiempo de `make setup` y `make datos` en `~/demo-limpia` con la caché de pip caliente (la línea de tiempo usa 35 s y 2 s).
- Duración de los dos INC-101 con los contenedores ajenos detenidos (la línea de tiempo usa 56 s y 66 s).
- Nombre de la interfaz Wi-Fi para `networksetup` (`networksetup -listallhardwareports`; la línea de tiempo usa `en0`).
- Nombre del proceso de la máquina virtual de Docker en el Monitor de Actividad y del que publica `127.0.0.1:8000` en `lsof` (la narración no los nombra).
- Que **Siguiente** tome INC-101 otra vez tras `--reiniciar` sin reiniciar Streamlit (según el código sí: el hilo del modo abre la base de nuevo en cada corrida).

La lista de evidencias, la trazabilidad con la rúbrica y la preparación antes de grabar están en [`docs/EVIDENCIAS.md`](EVIDENCIAS.md).
