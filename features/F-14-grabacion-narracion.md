# F-14 · Script de grabación y narración

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T18 |
| Agente | OpenAI/Sol/alto |
| Alterno | Claude/Sonnet/alto (si el principal se queda sin capacidad) |
| Dónde corre | Se escribe en cualquier lugar; se ensaya y se graba en tu Mac |
| Depende de | F-13 |
| Skills | `skills/evidencia-rubrica`, `skills/ovms-modelo` |
| Rúbrica y requisitos | Sección 3 (demo en una toma) y 4 (puertos y prueba sin red), y el requisito de 5 a 8 minutos |
| Estado | pendiente |

## Objetivo

Que la toma continua del video se grabe sola y a tiempo: un programa en Python con Playwright abre el tablero en un Chrome controlado y hace cada acción en su segundo, según la línea de tiempo del guion final. También hace los pasos de terminal y de red. Después de grabar, otro comando pega la narración por escena sobre el video usando el log de tiempos reales.

El script no graba la pantalla: QuickTime ya está grabando cuando empieza la cuenta regresiva.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `video/acciones.yaml` (línea de tiempo sacada de `docs/GUION_VIDEO.md` > Línea de tiempo de la toma)
- `video/grabar.py`
- `video/montar.py`
- `video/README.md`
- `video/requirements-video.txt` (Playwright con versión fija; aparte de `requirements.txt` para no tocar la app ni su SBOM)
- `pruebas/test_video.py`
- `.gitignore` (solo para agregar `video/salida/` y `video/narracion/`)

## Tareas

- [ ] `video/acciones.yaml`: una entrada por acción con `segundo`, `escena`, `tipo` (`terminal`, `navegador`, `red`, `espera`), `detalle` (comando literal o selector del tablero) y `narracion` (id de la escena). Copia exacta de la línea de tiempo de F-13; si algo no cuadra con la app, no lo inventes: anótalo en Pendientes.
- [ ] `python video/grabar.py verificar`: revisa las precondiciones (lista de abajo) y muestra cada una con ✓ o ✗ y qué hacer si falla. Las que no se pueden leer desde el script (No molestar, QuickTime grabando) se piden como confirmación manual.
- [ ] `python video/grabar.py reiniciar`: deja la base de incidentes en el estado de demo (INC-101 sin dictamen, bandeja humana vacía, auditoría de demo limpia) reutilizando `app/db.py` o `make datos`, sin duplicar el esquema. Pide confirmación antes de borrar.
- [ ] `python video/grabar.py ensayo`: corre toda la línea de tiempo sin apagar el Wi-Fi (lo simula y lo anota) y al final muestra, por acción, el segundo planeado, el real y el desfase. `--desde ESCENA` para ensayar una parte.
- [ ] `python video/grabar.py grabar`: cuenta regresiva de 5 segundos en la terminal, y luego cada acción en su segundo.
  - Navegador: Playwright con Chromium visible, ventana de tamaño fijo, abre `http://127.0.0.1:8501` y hace clics y esperas por selector del tablero, no por coordenadas.
  - Terminal: escribe y corre los comandos en una ventana visible de Terminal (AppleScript con `osascript`), con letra grande, para que se vean en el video.
  - OVMS: arranca con `scripts/iniciar_ovms.sh` (Docker) y espera a que el modelo responda en `127.0.0.1:8000` antes de seguir.
  - Red: apaga el Wi-Fi con `networksetup -setairportpower <interfaz> off` (la interfaz se detecta con `networksetup -listallhardwareports`), muestra que `ping -c 1 1.1.1.1` falla, repite INC-101, y vuelve a prender el Wi-Fi. El Wi-Fi se vuelve a prender siempre, también si hay error o Ctrl+C.
  - Si una acción tarda más de lo planeado, espera a que termine y corre las siguientes con el desfase; nunca se salta una acción.
- [ ] Log de tiempos en `video/salida/tiempos-<fecha>.csv`: hora real de inicio y fin de cada acción, segundo planeado, segundo real y desfase. El segundo 0 es el final de la cuenta regresiva.
- [ ] `python video/montar.py --video <archivo.mov> --tiempos <csv> --narracion video/narracion/`: toma un audio por escena (`escena-07.m4a`, etc.), lo coloca en el segundo real en que empezó esa escena según el log, mezcla con `ffmpeg` y exporta `video/salida/video-final.mp4` (H.264 y AAC). Avisa si un audio dura más que su escena y verifica con `ffprobe` que el total queda entre 5 y 8 minutos.
- [ ] Narración: el script solo recibe archivos de audio. Pueden ser de la voz de Rodolfo o sintéticos (aún lo consulta con su profesor). `video/README.md` explica cómo grabarlos por escena con el texto de `docs/GUION_VIDEO.md` > Narración por escena, y una opción sintética local con el comando `say` de macOS (sin servicios en la nube).
- [ ] `video/README.md`: precondiciones, comandos en orden (verificar, reiniciar, ensayo, grabar, montar) y qué hacer si algo falla a la mitad.
- [ ] `pruebas/test_video.py` con dobles: la línea de tiempo está ordenada y sin acciones encimadas, el Wi-Fi se restaura cuando una acción falla, el log calcula bien el desfase y el comando de `ffmpeg` se arma con los segundos del log. Sin abrir navegador, Docker ni red en las pruebas.

## Precondiciones para grabar

`grabar.py verificar` las revisa en este orden:

1. Python 3.12 con `.venv` del proyecto y `pip install -r video/requirements-video.txt`.
2. Chromium de Playwright instalado (`python -m playwright install chromium`).
3. Docker Desktop abierto y respondiendo.
4. Imagen de OVMS y modelo Qwen3-4B INT4 ya descargados y convertidos en `modelos/` (la toma no descarga nada).
5. Puertos 8000 y 8501 libres antes de empezar.
6. Base reiniciada con `grabar.py reiniciar`.
7. Mac conectada a la corriente (`pmset -g batt`).
8. No molestar activado y apps ajenas a la demo cerradas (confirmación manual).
9. Resolución de pantalla fija, la que dice el guion (`system_profiler SPDisplaysDataType`).
10. QuickTime grabando la pantalla completa antes de la cuenta regresiva (confirmación manual).
11. Permisos de macOS para la Terminal: Accesibilidad y Automatización (para escribir comandos en la ventana visible), y que `networksetup` pueda cambiar el Wi-Fi sin pedir contraseña a la mitad de la toma.
12. Wi-Fi prendido al empezar.

## Criterios de aceptación

- [ ] `grabar.py ensayo` corre la toma completa en la Mac y el desfase de cada acción es de 2 segundos o menos, salvo las esperas del modelo, que quedan anotadas.
- [ ] La toma termina con el Wi-Fi prendido, también cuando se interrumpe a la mitad.
- [ ] La app solo se abre en `127.0.0.1`; el script no abre conexiones a internet durante la toma.
- [ ] `montar.py` produce un mp4 de 5 a 8 minutos con la narración alineada al log.
- [ ] `make check` en verde.
- [ ] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`, incluida la dependencia de Playwright en Pendientes para el orquestador.

## Referencias

- `docs/GUION_VIDEO.md` > Línea de tiempo de la toma y Narración por escena (F-13)
- `docs/SDD.md` > Demo del agente, Evidencia y pruebas
- `scripts/iniciar_ovms.sh`, `scripts/iniciar_tablero.sh`, `scripts/prueba_salida.py`
- `app/tablero.py` (selectores del tablero)
