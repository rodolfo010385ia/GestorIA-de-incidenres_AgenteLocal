# Ensayar, grabar y montar la demo

QuickTime captura la pantalla. El script automatiza la toma continua de las escenas
7 a 13, desde el primer `ls` hasta el dictamen sin Wi-Fi. El resto de las escenas y
la narración se graban aparte siguiendo el [guion](../docs/GUION_VIDEO.md).

## Preparación en la Mac

Desde la raíz del repositorio, instala las herramientas y descarga los paquetes
antes de grabar. Ten Docker Desktop abierto, la imagen
`openvino/model_server:2026.5.0` y el Qwen3-4B INT4 convertidos según el
[README principal](../README.md). Para el montaje, instala `ffmpeg` y `ffprobe`.
Si preparaste binarios locales en `video/salida/bin/`, agrega ese directorio
al PATH de la sesión de montaje con `export PATH="$PWD/video/salida/bin:$PATH"`.

```sh
source .venv/bin/activate
python -m pip install -r video/requirements-video.txt
python -m playwright install chromium
python -m pip download --only-binary=:all: -r requirements.txt --dest video/salida/ruedas
```

Pon el ZIP de la demo y su SHA-256 en `~/demo-limpia`. El guion usa
`gestor-ia-incidentes-v1.0.1.zip` y `gestor-ia-incidentes-v1.0.1.zip.sha256`.
Genera el paquete de entrega a partir del tag de release con
`scripts/empaquetar.sh v1.0.1`. Puedes ensayar con un ZIP de tu revisión local
generado con el mismo prefijo de directorio y un SHA-256 correspondiente. Identifícalo
como una copia de ensayo. Usa `--carpeta-demo RUTA` para trabajar en otra carpeta.
Cada toma descomprime una copia nueva. Entre corridas, mueve la carpeta
`gestor-ia-incidentes` extraída a un archivo de ensayos o usa otra carpeta limpia.

En la sesión gráfica, prepara la pantalla principal a 1920×1080, enchufa la Mac,
activa No molestar y cierra apps ajenas. Configura un perfil de Terminal con letra
de 18 a 20 puntos. Coloca el Monitor de Actividad en CPU, arriba a la derecha.
El controlador abre las dos pestañas de trabajo a la izquierda y la ventana de
`docker stats` abajo a la derecha. Si Terminal no abre la segunda pestaña en
la ventana inicial, el controlador muestra sus comandos en otra ventana a la izquierda.
Chromium ocupa la pantalla principal con zoom de 140 % y dibuja un puntero amarillo que marca cada clic. Si fijas otra
resolución, pasa su valor de `system_profiler SPDisplaysDataType` con `--resolucion`
y comprueba el encuadre antes de grabar.

En **Ajustes del Sistema → Privacidad y seguridad**, permite a Terminal controlar
Terminal y System Events en **Automatización** y permite las pulsaciones en
**Accesibilidad**. Ejecuta los comandos desde Terminal para usar esos permisos.
Concede a QuickTime el permiso de grabación de pantalla si macOS lo solicita.
Comprueba que `networksetup` pueda cambiar el estado de Wi-Fi sin diálogo ni
contraseña. El script detecta la interfaz, prueba el comando de encendido y, si lo
necesita, prueba `sudo -n`. Si el equipo requiere autorización temporal, prepárala
antes de grabar. Desconecta Ethernet, VPN y tethering para que al apagar Wi-Fi no
quede una ruta a internet. Comprueba que los puertos 8000 y 8501 estén libres.

## Verificar, reiniciar, ensayar y grabar

Ejecuta los pasos desde Terminal, en la raíz del repositorio y con `.venv` activa.

```sh
# Diagnóstico inicial. Confirma QuickTime solo cuando esté grabando de verdad.
python video/grabar.py verificar

# Si hace falta, recrea la base de demo y limpia la auditoría y salidas sintéticas.
python video/grabar.py reiniciar

# Toma completa con Wi-Fi encendido y ping simulado.
python video/grabar.py ensayo
# O, desde una carpeta limpia, prepara las escenas previas sin pausas y mide desde la 12.
python video/grabar.py ensayo --desde 12

# Prepara otra carpeta limpia e inicia QuickTime en pantalla completa.
python video/grabar.py grabar
```

`verificar` informa de todas las precondiciones y sale con código 1 si falta
alguna. Durante el diagnóstico inicial es normal que las comprobaciones de base
o QuickTime estén pendientes. `reiniciar` solicita confirmación antes de tocar
la base, la auditoría y las salidas de los incidentes sintéticos. Durante el
ensayo, la instalación de la copia extraída y ambos análisis son reales. Las
copias locales de README y RESULTADOS se abren antes de la cuenta regresiva.

En los CSV ignorados de `video/salida/tiempos-*.csv`, el segundo cero es el final
de la cuenta regresiva. `segundo_real` marca el inicio de la acción y
`segundo_visible` el instante en que puede ejecutarse tras sus dependencias.
También quedan la hora de inicio y fin, el segundo de fin, el desfase visible y
el estado de cada fila. Las esperas del modelo se miden en las acciones de
dictamen. Compara el desfase con el límite de 2 s y la toma con el presupuesto
de 3:50 del guion. Si se alarga una espera, las siguientes acciones se desplazan.

Si falla un comando o se interrumpe la toma, conserva el CSV y mira la pestaña
de Terminal que falló. La primera acción de limpieza vuelve a encender Wi-Fi
si el script lo apagó y verifica el estado. `Ctrl+C`, `SIGTERM` y `SIGHUP` pasan
por ese bloque. Si el proceso se mata a la fuerza o la Mac se apaga, usa el menú
de Wi-Fi o ejecuta `networksetup -setairportpower en0 on` si la interfaz es
`en0`. Si persiste una escucha del ensayo, identifica el proceso con
`lsof -nP -iTCP:8000 -iTCP:8501 -sTCP:LISTEN` y detén el proceso de demo.
Tras resolver el fallo, vuelve a ensayar desde una carpeta limpia.

## Escenas 1 a 6

`python video/escenas.py` muestra cada pantalla en el segundo del guion (150 s) para
grabarla con QuickTime; pide Enter cuando ya esté grabando. El diagrama (GitHub) y la
model card (Hugging Face) se cargan antes de grabar y necesitan internet. No necesita
OVMS. `--capturas RUTA` guarda una captura de cada pantalla sin grabar.

## Escenas 14 a 17

`python video/escenas.py --cierre` muestra las pantallas de cierre (90 s) igual que las
escenas 1 a 6. Usa el ZIP de `~/demo-limpia` para verificar el SHA-256 en Terminal.

## Narración y montaje

Graba una pista por escena con el texto del apartado **Narración por escena**
del guion. Exporta en M4A y nombra las pistas `escena-01.m4a` a
`escena-17.m4a` en `video/narracion/`. Para las escenas de la toma, mira el
video al grabar la voz e incluye dentro del M4A las pausas que correspondan a
los fragmentos de la escena según el CSV. Recorta el silencio inicial antes
de la primera frase. Puedes grabar en QuickTime con **Nueva grabación de
audio**. Para voz local, si la acepta el profesor, guarda el texto de la
escena en `video/narracion/escena-07.txt` y usa una voz en español instalada.

```sh
mkdir -p video/narracion
say -v '?' | grep 'es_'
say -v Paulina -r 140 -f video/narracion/escena-07.txt -o video/narracion/escena-07.aiff
ffmpeg -i video/narracion/escena-07.aiff -c:a aac video/narracion/escena-07.m4a
```

Arma el MOV base con las escenas 1–6, luego la toma continua de QuickTime
recortada desde el cero del CSV hasta la fila `fin`, y por último las escenas
14–17. Conserva los inicios y duraciones del guion para las secciones externas
a la toma. Por defecto el cero del CSV cae en 2:30 del MOV. Si empieza en otro
segundo, indícalo en `--inicio-toma`. El montaje usa las marcas reales para
7–13 y desplaza las escenas 14–17 junto con el final de la toma. La pista de
voz reemplaza el audio del MOV base.

```sh
python video/montar.py \
  --video video/salida/base.mov \
  --tiempos video/salida/tiempos-AAAAmmdd-HHMMSS-ffffff.csv \
  --narracion video/narracion/ \
  --inicio-toma 150
```

### Acelerar las esperas del modelo

En el ensayo de T18 los dos INC-101 tardaron más de lo previsto y el video
completo pasaba de 8 minutos. `--acelerar 8` acelera solo los tramos en que la
toma esperaba el dictamen (filas `dictamen` y `dictamen_offline` del CSV) y les
pone un rótulo con la duración real y la velocidad. El resto va a velocidad
normal. Con los tiempos del ensayo, 6:11 de toma quedan en 3:51. Antes de
entregar, confirma con el profesor que esto cuenta como una sola toma.

En la toma grabada (tiempos-20261212-182122-948167.csv) la primera espera fue de unos
228 s: con 8x el video daría 8:23, así que se usa `--acelerar 32` (7:54). El montaje
admite de 1 a 32.

Las voces se graban sobre el video ya acelerado. Exporta primero una vista
previa muda, que también imprime el segundo en que empieza cada escena:

```sh
python video/montar.py --video video/salida/base.mov \
  --tiempos video/salida/tiempos-AAAAmmdd-HHMMSS-ffffff.csv \
  --vista-previa --acelerar 32
```

Después monta con `--narracion video/narracion/ --acelerar 32`. La vista previa
queda en `video/salida/vista-previa.mp4`.

El resultado es `video/salida/video-final.mp4` en H.264/AAC. Si un archivo de
voz excede el espacio de su escena, el script avisa antes de montar. Ajusta la
voz y revisa el resultado escuchando el inicio y fin de cada escena. La
duración debe estar entre 5 y 8 minutos. Mueve una exportación anterior antes
de volver a montar.

Referencias técnicas: [red en Playwright](https://playwright.dev/python/docs/network),
[parámetros de OVMS](https://docs.openvino.ai/2026/model-server/ovms_docs_parameters.html)
y [filtros de FFmpeg](https://ffmpeg.org/ffmpeg-filters.html).
