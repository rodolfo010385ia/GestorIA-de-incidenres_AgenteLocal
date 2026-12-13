# Evidencias del video · Gestor IA de Incidentes (Unidad 5)

Versión de F-12 (turno T16), actualizada en F-13 (turno T17, 12 de diciembre de 2026) al guion final. Lista de lo que debe verse en pantalla, con la escena de [`docs/GUION_VIDEO.md`](GUION_VIDEO.md) donde aparece, de dónde sale y cuándo se captura. Las casillas se marcan en el ensayo de F-14 y al grabar.

Las capturas están en [`docs/capturas/`](capturas/) con el nombre que se indica en cada punto; son cuadros recortados de las grabaciones del video, sin datos reales ni llaves, con la columna de usuario de `lsof` tapada.

Momentos de captura:

- **Antes (con red):** se graba o captura antes de la toma, con el Wi-Fi encendido.
- **Toma:** dentro de la toma continua (escenas 7 a 13); no se corta.
- **Aparte:** escenas de las secciones 1, 2 y 5, grabadas por separado y editadas.

## 1. Lista de evidencias

### Sección 1 · Problema (15 puntos)

- [ ] **Tabla del problema** (situación, brecha, impacto y necesidad) · escena 1 · `docs/SDD.md` > Problema y afirmación de localidad · aparte · `docs/capturas/01-problema.png`
- [ ] **Frase «inferencia local, offline-capable»** dicha y escrita · escena 2 · `SOVEREIGNTY.md` (primera línea) · aparte
- [ ] **Perfil de la Mac**: i9-9880H, 8 núcleos y 16 hilos, 32 GiB, Radeon Pro 5500M y UHD 630, sin NPU, OpenVINO solo ve `CPU` · escena 2 · `scripts/perfil_maquina.sh`, `HARDWARE_PLAN.md` > Mac de referencia, Monitor de Actividad · aparte · `docs/capturas/02-perfil-mac.png`
- [ ] **Datos sintéticos** · escena 2 · `datos/README.md`, `datos/incidentes/INC-101.json` · aparte

### Sección 2 · Diseño (20 puntos)

- [ ] **Diagrama con la solicitud recorrida** (pasos 1 a 7) · escena 3 · mermaid de `docs/SDD.md` > Arquitectura, renderizado en GitHub · aparte, con red · `docs/capturas/03-diagrama.png`
- [ ] **Model card de Qwen3-4B** (Apache 2.0, parámetros) · escena 4 · Hugging Face · **antes (con red)**, nunca con el Wi-Fi apagado · `docs/capturas/04-model-card.png`
- [ ] **Hipótesis 1.7B contra 4B y si se cumplió**: 6/14 contra 14/14 apps, 2,90 contra 1,78 tokens/s · escena 4 · `docs/RESULTADOS.md` > Benchmark de los dos modelos · aparte
- [ ] **Comando de conversión** `optimum-cli export openvino ... --weight-format int4 --sym --group-size 128 --ratio 1.0` · escena 5 · `HARDWARE_PLAN.md` > Modelos y conversión, `scripts/convertir_modelo.sh` · aparte
- [ ] **Tamaño antes y después**: 7,52 GiB a 2,13 GiB (4B) · escena 5 · `HARDWARE_PLAN.md` · aparte
- [ ] **Qué se perdió al comprimir**: no medido (el modelo sin comprimir no se corrió en la Mac; se dice). Ya en INT4, 12/14 líneas exactas · escena 5 · `docs/RESULTADOS.md`, `RISKS.md` > Aprendizaje 1 · aparte
- [ ] **`HARDWARE_PLAN.md` con memoria y opción fuera de la Mac**: estimación de ~4,5 GB, caché KV de 576 MiB, OVMS a 3,27 GiB, servidor interno con Xeon · escena 6 · `HARDWARE_PLAN.md` > Memoria y latencia y > Alternativa de infraestructura · aparte · `docs/capturas/06-hardware-plan.png`

### Sección 3 · Demo en una toma (25 puntos)

- [ ] **Paquete verificado**: `shasum -a 256 -c gestor-ia-incidentes-v1.0.1.zip.sha256` con `OK` · escena 7 · README, opción B · toma · `docs/capturas/07-shasum-ok.png`
- [ ] **Instalación desde el README en carpeta limpia**: `shasum` y `unzip` en una línea, `make setup`, `make datos`; en la pestaña 2, enlace a `modelos/` con `$REPO`, `scripts/perfil_maquina.sh` y `make ovms` en paralelo · escena 7 · README, pasos 1 a 5 · toma
- [ ] **Comando de descarga y conversión del modelo** visible · escena 7 · README, paso 5, en la copia local que `video/grabar.py` abre antes de la toma · toma
- [ ] **Arranque de OVMS**: `make ovms` imprime `/v3/models` con `qwen3-4b` · escena 8 · `scripts/iniciar_ovms.sh` · toma
- [ ] **Dispositivo declarado**: barra lateral con «¿Dónde corre el modelo?» (OpenVINO Model Server 2026.5.0, `qwen3-4b`, INT4, CPU, `127.0.0.1:8000`), «Lo que ve OpenVINO» (`['CPU']`) y «La máquina» (GPU leída de `salidas/perfil_maquina.json`, NPU No disponible) · escena 8 · `app/tablero.py` · toma · `docs/capturas/08-panel-maquina.png`
- [ ] **Tarea principal INC-101**: Siguiente en «Por pasos»; «Herramientas que usó el agente, en orden» con `leer_incidente`, `revisar_logs`, `proponer_accion`; Portal RH, línea 62, severidad Alta · escena 9 · tablero · toma · `docs/capturas/09-inc-101.png`
- [ ] **Uso del dispositivo**: CPU en el Monitor de Actividad (proceso de la VM de Docker) y solo memoria en `docker stats ovms --format "table {{.Name}}\t{{.MemUsage}}"` (HC-11) · escenas 8 y 9 · toma · `docs/capturas/09-monitor.png`
- [ ] **Latencia en pantalla**: caja «Última respuesta» con «Tiempo total», «Primer token (TTFT)» y «Velocidad»; se señalan, no se leen en voz alta · escena 9 · tablero · toma
- [ ] **Aprobación humana y archivo final**: «Bandeja de intervención humana» con motivo `severidad`, Aprobar, `cat salidas/INC-101.json` · escena 10 · tablero y terminal · toma · `docs/capturas/10-aprobado.png`

### Sección 4 · Evidencia (20 puntos)

- [ ] **Wi-Fi apagado**: `networksetup -setairportpower en0 off`, ícono de la barra de menú y `ping -c 1 -t 2 1.1.1.1` fallido · escena 11 · toma · `docs/capturas/11-sin-red.png`
- [ ] **Puertos**: `lsof -nP -iTCP -sTCP:LISTEN` con solo `127.0.0.1:8000` y `127.0.0.1:8501` · escena 12 · toma · `docs/capturas/12-lsof.png`
- [ ] **Misma tarea sin red**: INC-101 otra vez tras `scripts/cargar_datos.py --reiniciar`, mismo dictamen · escenas 11 y 13 · toma · `docs/capturas/13-dictamen-sin-red.png`
- [ ] **Guardia de salida**: `scripts/prueba_salida.py` con el evento `salida_bloqueada` a `prueba-salida.invalid:443` · escena 12 · toma
- [ ] **Log de auditoría JSON**: `tail -n 3 logs/audit.jsonl` (termina con el evento `salida_bloqueada`; sin secretos) · escena 12 · toma · `docs/capturas/12-auditoria.png`
- [ ] **Tabla de pruebas en 4 categorías** (comportamiento, localidad, hardware, runtime) · escena 13 · `docs/RESULTADOS.md` > Tabla de pruebas · toma
- [ ] **Reproducibilidad**: INC-101 tres veces a temperatura 0, 3/3 dictámenes idénticos · escena 13 · `docs/RESULTADOS.md` · toma
- [ ] **Caso fallido y su ajuste**: INC-110 con la línea 999 inventada, de 1/1 `Diagnosticado` a 1/1 `Requiere humano` (`cita_invalida`) · escena 13 · `docs/RESULTADOS.md` > Caso fallido y ajuste de cita · toma
- [ ] **Componentes locales: 8 de 12** y por qué se aceptan los otros 4 · escena 13 · `SOVEREIGNTY.md` > 1, `docs/RESULTADOS.md` · toma
- [ ] **Prueba que no se hizo**: logs reales y carga en paralelo · escena 13 · narración · toma

### Sección 5 · Riesgos y entrega (20 puntos)

- [ ] **Matriz de riesgos** · escena 14 · `RISKS.md` > 1. Matriz de riesgos · aparte · `docs/capturas/14-matriz.png`
- [ ] **Mitigación con antes y después en los mismos 14 casos**: 821 a 0 en logs leídos, 13/14 a 0/14 dictámenes, 13/84 a 0/84 eventos de auditoría; INC-111 sin el Bearer · escena 14 · `docs/RESULTADOS.md` > Mitigación de secretos, `scripts/contar_secretos.py` · aparte · `docs/capturas/14-antes-despues.png`
- [ ] **SBOM**: `sbom/python.cdx.json` (74 componentes) y `sbom/ovms.cdx.json` (7.022 componentes) · escena 15 · aparte
- [ ] **Paquete verificado** (la línea `OK` de la escena 7) · escena 15 · aparte, retomando la captura de la toma
- [ ] **Política como configuración**: `politicas/bloqueada.yaml` junto a `politicas/ajustable.yaml` · escena 15 · aparte · `docs/capturas/15-politicas.png`
- [ ] **`SOVEREIGNTY.md` con decisión de liberación**: piloto interno solo con datos sintéticos, la evidencia y lo que impide liberarlo · escena 16 · aparte · `docs/capturas/16-soberania.png`
- [ ] **2 aprendizajes y 1 limitación** · escena 17 · `RISKS.md` > 4. Cierre · aparte

### Entrega

- [ ] Repositorio público que abre sin pedir acceso, con `README.md`, `env_example` y `sbom/`, sin modelos, `.env`, `estado.db`, `logs/`, `salidas/` ni llaves (`git ls-files` limpio).
- [ ] Release `v1.0.1` con `gestor-ia-incidentes-v1.0.1.zip` y su `.sha256`, hecho con `scripts/empaquetar.sh v1.0.1` (pendiente del dueño en `MEMORY.md`).
- [ ] Enlace al repositorio y al video en la portada del Formato_Reporte_U5 y en la descripción del video.
- [ ] Video de 5 a 8 minutos, secciones en orden, MP4 o enlace no listado en la carpeta de la LMS.

## 2. Trazabilidad con el nivel Excelente de la rúbrica

Cada punto de «Excelente» de `skills/evidencia-rubrica/SKILL.md` y de `docs/SDD.md` > Trazabilidad tiene escena y evidencia.

| Sección | Punto de «Excelente» | Escena | Evidencia |
| --- | --- | --- | --- |
| 1 | Situación, brecha, impacto y necesidad | 1 | Tabla del problema |
| 1 | Afirmación de localidad precisa y tipo de arquitectura | 2 | «Inferencia local, offline-capable»; totalmente local, integrada internamente en producción |
| 1 | Perfil de la máquina (CPU, GPU/NPU, RAM) | 2 | `perfil_maquina.sh` y Monitor de Actividad |
| 1 | Análisis crítico de soberanía | 2 | Qué sale (descargas, telemetría) y qué no (tickets, logs) |
| 2 | Recorrido de una solicitud por el diagrama | 3 | Diagrama con pasos 1 a 7 |
| 2 | Por qué ese modelo, con model card | 4 | Model card y benchmark 1.7B contra 4B |
| 2 | Precisión, comando de optimum-cli/NNCF, tamaño antes y después | 5 | Comando y 7,52 a 2,13 GiB |
| 2 | Runtime y dispositivo justificados | 6 | OVMS en Docker, CPU, frente a GenAI incrustado |
| 2 | Estimación de memoria y opción de nube | 6 | `HARDWARE_PLAN.md` |
| 3 | Instalar desde el README en una toma | 7 | `shasum`, `unzip`, `make setup`, `make datos`, `make ovms` |
| 3 | Terminar la tarea principal | 9 y 10 | INC-101, aprobación, `salidas/INC-101.json` |
| 3 | Uso del dispositivo y latencia en pantalla | 8 y 9 | Barra lateral del tablero, Monitor de Actividad, caja «Última respuesta» |
| 4 | Puertos expuestos | 12 | `lsof` |
| 4 | Tarea repetida con red restringida | 11 y 13 | Wi-Fi apagado, `ping` fallido, mismo dictamen |
| 4 | Log de auditoría JSON | 12 | `logs/audit.jsonl` y `prueba_salida.py` |
| 4 | Tabla de 4 categorías y reproducibilidad | 13 | `docs/RESULTADOS.md` |
| 4 | Un caso fallido con su ajuste | 13 | INC-110, línea 999 |
| 4 | Componentes locales (8 de 12) | 13 | `SOVEREIGNTY.md` |
| 5 | Una mitigación con antes y después en los mismos casos | 14 | 821 a 0 y 13/14 a 0/14 |
| 5 | SBOM | 15 | `sbom/` |
| 5 | Paquete verificado | 7 y 15 | `shasum -a 256 -c` con `OK` |
| 5 | Política como configuración (bloqueada y ajustable) | 15 | `politicas/*.yaml` |
| 5 | `SOVEREIGNTY.md` con decisión de liberación | 16 | Decisión y evidencia |
| 5 | 2 aprendizajes y 1 limitación | 17 | `RISKS.md` > Cierre |
| Video | 5 a 8 minutos, en orden | Todas | 7:30 planeado (toma de 3:30); lectura de 6:49 |

## 3. Preparación antes de grabar

### Datos y pantalla

- [ ] Notificaciones apagadas (modo Concentración) y escritorio limpio.
- [ ] Pestañas del navegador ajenas a la demo cerradas. Antes de la toma, con Wi-Fi, quedan cargadas la pestaña «README» y la pestaña «RESULTADOS» (`docs/RESULTADOS.md`) como copias locales que abre `video/grabar.py`; no necesitan red. La model card se graba aparte, con red.
- [ ] Ningún dato real en pantalla: historial de la terminal limpio (`clear` y una sesión nueva), sin correos, rutas con el nombre de usuario ni llaves; revisar la barra del navegador y el Finder.
- [ ] `.env` fuera de la vista; la demo usa los valores predeterminados de `env_example`.
- [ ] Terminal con letra de 18 a 20 puntos; navegador al 125 %; ventana del tablero de al menos 1280 px (HC-10).
- [ ] Pantalla dividida: terminal (pestañas 1 y 2) y tablero a la izquierda; Monitor de Actividad (CPU y Memoria) y la terminal 3 para `docker stats ovms` a la derecha.
- [ ] En la pestaña 2, `export REPO=<ruta del repositorio>` fuera de cámara (luego `clear`), para que el enlace a `modelos/` no muestre la ruta personal.

### Máquina

- [ ] Contenedores de otros proyectos detenidos (Supabase y demás) para que la latencia y la RAM sean las de la demo (HC-02, HC-03) y `lsof` no muestre puertos ajenos (HC-04).
- [ ] Receptor AirPlay y Handoff apagados (Control Center 5000/7000 y `rapportd`); apps que escuchan en loopback cerradas (Ollama, editores).
- [ ] Repetir `lsof -nP -iTCP -sTCP:LISTEN` y confirmar que, con el gestor arriba, solo salen `127.0.0.1:8000` y `127.0.0.1:8501`.
- [ ] Imagen `openvino/model_server:2026.5.0` ya descargada y modelo convertido en `modelos/` (la imagen y el modelo no se descargan en la toma; con `video/grabar.py`, `make setup` instala desde ruedas locales, sin PyPI).
- [ ] Ningún contenedor llamado `ovms` corriendo antes de la toma (`docker stop ovms`).
- [ ] Caché de pip caliente: una instalación previa en otra carpeta; medir cuánto tarda `make setup`.
- [ ] Si la Mac usa cable de red, desconectarlo en la escena 11; si no, el `ping` no falla.
- [ ] Confirmar el nombre de la interfaz Wi-Fi con `networksetup -listallhardwareports` (el guion usa `en0`) y volver a encenderla al terminar la toma (`networksetup -setairportpower en0 on`).

### Repositorio y paquete

- [x] Tag `v1.0.1` creado y `scripts/empaquetar.sh v1.0.1` ejecutado; el zip y su `.sha256` en el release de GitHub.
- [ ] `~/demo-limpia` recreada justo antes de grabar, con solo el zip y su `.sha256`.
- [ ] `politicas/ajustable.yaml` en `modo: pasos`, `lote: 1`, `umbral_confianza: 0.7`, `modelo_activo: qwen3-4b`.

### Ensayo

- [ ] Ensayar la toma completa dos veces con cronómetro; meta de 3:30 o menos para las escenas 7 a 13.
- [ ] Anotar el tiempo real de carga de OVMS, de `make setup`, de `make datos` y de cada INC-101; si difieren de la línea de tiempo de `docs/GUION_VIDEO.md`, esos tiempos la reemplazan.
- [ ] Confirmar que, tras `scripts/cargar_datos.py --reiniciar`, el tablero vuelve a tomar INC-101 con Siguiente sin reiniciar Streamlit.
- [ ] Anotar el nombre del proceso de la VM de Docker en el Monitor de Actividad y el del proceso que publica `127.0.0.1:8000` en `lsof`.
- [ ] Grabar en 1920×1080 con micrófono (QuickTime u OBS).

## 4. Por verificar en la Mac antes de grabar

| Punto | Por qué | Origen |
| --- | --- | --- |
| Latencia de INC-101 con los contenedores ajenos detenidos | La línea de tiempo usa 56 s con red y 66 s sin red (G-B); con contenedores ajenos fue de 108 a 126 s y la toma pasaría de 3:30 | HC-02, HB-01 |
| RAM disponible de macOS ≥ 16 GiB durante la demo | Con contenedores ajenos el mínimo fue 10,75 GiB | HC-03, HB-06 |
| Puertos ajenos en `*` | Saldrían en el `lsof` de la escena 12 | HC-04, H-12 |
| Ventana del tablero ≥ 1280 px | A 1024 px los botones de la bandeja se cortan | HC-10 |
| Tiempo de carga de OVMS | No está medido; la escena 8 supone que termina en menos de 30 s, mientras corre `make setup` | Escena 8 |
| Tiempo de `make setup` y `make datos` en `~/demo-limpia` | La línea de tiempo usa 35 s (G-C, en un clon) y 2 s (no medido aparte) | Escena 7 |
| Nombre de la interfaz Wi-Fi | La escena 11 usa `en0` en `networksetup` | Escena 11 |
| Re-análisis de INC-101 tras `--reiniciar` sin reiniciar el tablero | La escena 11 depende de ello; según el código, el hilo del modo abre la base en cada corrida | Escena 11 |
| Nombre del proceso de la VM de Docker (Monitor de Actividad) y del que publica `127.0.0.1:8000` (`lsof`) | Se señalan en las escenas 9 y 12; la narración no los nombra | Escenas 9 y 12 |
