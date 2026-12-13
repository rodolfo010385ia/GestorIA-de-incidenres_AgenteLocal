# Guion de voz, ajustado a la toma grabada

Ajustado a la toma del 12 de diciembre de 2026 (`tiempos-20261212-182122-948167.csv`) montada con `--acelerar 32`: el video dura 7:54. Si repites la toma, estos tiempos cambian.

## Cómo grabar

- Un archivo por escena en `video/narracion/`: `escena-01.m4a` a `escena-17.m4a` (QuickTime > Archivo > Nueva grabación de audio).
- El primer número de cada línea es **el segundo de ese audio** en que empiezas la frase. Entre frases deja silencio dentro del mismo archivo.
- En las escenas 7 a 13, graba mirando `video/salida/vista-previa.mp4`: empieza a grabar cuando el video llegue al minuto de la escena.
- Empieza a hablar sin silencio inicial. Ningún audio puede durar más que su escena.

## Escenas antes de la toma (falta grabar la pantalla)

### Escena 1 · video 0:00 · dura 25 s
Pantalla: tablero con los 14 incidentes en `Nuevo` y la tabla del problema de `docs/SDD.md`.

> Coordino el soporte de unas cincuenta aplicaciones web que fallan a diario. Hoy el triage es manual: depende de quién esté de guardia, tarda y asigna mal tickets. Y los logs traen correos, IPs y tokens que no puedo pegar en un chat en la nube. Necesito un primer diagnóstico local, con evidencia y con una persona decidiendo.

### Escena 2 · video 0:25 · dura 35 s
Pantalla: `scripts/perfil_maquina.sh`, Monitor de Actividad y `head -5 datos/incidentes/INC-101.json`.

> Mi afirmación es inferencia local, offline-capable: el modelo y el estado no salen de esta Mac, incluso sin Wi-Fi. Hoy es totalmente local; en producción iría a un servidor interno. Mi equipo: i9 de ocho núcleos, 32 gigas, una Radeon que OpenVINO no usa en macOS y sin NPU. Los incidentes son sintéticos. Local no es soberano: imagen, pesos y librerías son de terceros, y salen la descarga inicial y la telemetría de Docker y macOS. Ningún ticket ni log.

### Escena 3 · video 1:00 · dura 25 s
Pantalla: diagrama de `docs/SDD.md` > Arquitectura, en GitHub.

> Antes, alguien de guardia abría el log, buscaba la app y escribía el diagnóstico a mano. Ahora sigo INC-101: presiono Siguiente, el programa carga el incidente y su log redactado, el agente consulta al modelo en OVMS por 127.0.0.1, guarda dictamen y auditoría, y el caso llega a mi bandeja. Nada de ese recorrido necesita internet.

### Escena 4 · video 1:25 · dura 25 s
Pantalla: model card de Qwen3-4B y luego el benchmark de `docs/RESULTADOS.md`.

> Uso Qwen3-4B, licencia Apache 2.0. Busqué el más pequeño que hiciera la tarea, con esta hipótesis: si cambio Qwen3-1.7B por el 4B, acierta la app en más incidentes a cambio de menos velocidad. El 1.7B acertó 6 de 14 apps a 2,9 tokens por segundo; el 4B, 14 de 14 a 1,8. La hipótesis se cumplió.

### Escena 5 · video 1:50 · dura 20 s
Pantalla: `HARDWARE_PLAN.md` > Modelos y conversión.

> Convertí con optimum-cli y NNCF a INT4 simétrico, grupos de 128, en Docker, porque no hay paquete para Mac Intel. Pasó de 7,5 a 2,1 gigas. No medí el original, así que no sé cuánto se perdió; comprimido, acierta la línea exacta en 12 de 14.

### Escena 6 · video 2:10 · dura 20 s
Pantalla: `HARDWARE_PLAN.md` > Memoria y latencia.

> Uso OVMS y no GenAI incrustado, que necesita OpenVINO dentro de mi Python. OVMS corre en Docker, en CPU, solo en 127.0.0.1. Estimé 4,5 gigas en total; OVMS llegó a 3,3. Si no cupiera, iría a un servidor interno con Xeon. Mi limitación es la latencia.

## La toma (ya grabada)

### Escena 7 · video 2:30 · dura 42 s
- **0 s** · Desde aquí, una sola toma sin cortes.
- **3 s** · Carpeta limpia: el paquete y su suma. Verifico el SHA-256, descomprimo, instalo con versiones fijas y cargo los datos sintéticos.
- **12 s** · En otra terminal enlazo el modelo, guardo el perfil y arranco OVMS.
- **18 s** · El modelo no se descarga en la toma: este es el comando de descarga y conversión, paso cinco del README.
- **28 s** · Mientras termina la instalación, OVMS carga el modelo en la CPU.

### Escena 8 · video 3:12 · dura 17 s
- **0 s** · OVMS ya anunció qwen3-4b.
- **4 s** · Tablero: Qwen3-4B en INT4, en OVMS, sobre CPU. OpenVINO solo ve la CPU; no hay NPU.

### Escena 9 · video 3:30 · dura 73 s
- **0 s** · Modo por pasos. Presiono Siguiente y toma INC-101, el primero de la cola: error 502 en el Portal RH.
- **9 s** · Primero el programa, no el modelo, carga el incidente y su log, porque sin ellos no hay diagnóstico. Los correos, IPs y tokens ya llegan redactados.
- **21 s** · Fíjense en el monitor: la CPU sube en la máquina virtual de Docker, donde corre OVMS. La GPU no participa.
- **32 s** · Luego el modelo decide si pide otra herramienta o propone. Tiene cinco, todas de lectura salvo la que propone; en las corridas medidas propone directo, sin buscar en runbooks ni en el historial.
- **48 s** · En esta toma fue mucho más lento que en mis pruebas: más de cuatro minutos. Por eso el video se acelera.
- **63 s** · Encontró la línea 62: venció el certificado TLS de autenticación. Severidad Alta. Quedan tiempo y velocidad en pantalla.

### Escena 10 · video 4:44 · dura 13 s
- **0 s** · Severidad Alta: cae en la bandeja humana. Lo apruebo y el dictamen queda en salidas, en JSON. El agente propone; decide una persona.

### Escena 11 · video 4:57 · dura 13 s
- **0 s** · Ahora la evidencia, sin cortar. Apago el Wi-Fi; el ping a internet falla. Reinicio la base y repito el mismo INC-101 sin red.

### Escena 12 · video 5:11 · dura 26 s
- **0 s** · Con lsof, el netstat de Mac: OVMS y el tablero, solo en 127.0.0.1. Lo demás es ajeno.
- **10 s** · Pruebo la guardia: la app intenta salir a internet y se bloquea antes de resolver el nombre.
- **18 s** · El bloqueo queda en el log de auditoría, en JSON, una línea por evento y sin secretos.

### Escena 13 · video 5:37 · dura 47 s
- **0 s** · Tabla de pruebas en cuatro categorías: comportamiento, localidad, hardware y runtime. Con el 4B, 14 de 14 apps, 12 de 14 líneas exactas y 13 de 14 decisiones de revisión correctas.
- **14 s** · INC-101 tres veces a temperatura cero: tres dictámenes idénticos.
- **18 s** · Caso fallido: una línea 999 inventada pasaba como diagnosticada; ahora va a revisión humana.
- **27 s** · Ocho de doce componentes son locales; el resto, descargas y telemetría. No probé logs reales ni carga en paralelo.
- **41 s** · Y sin red: Portal RH, línea 62, igual que con red.

## Escenas después de la toma (falta grabar la pantalla)

### Escena 14 · video 6:24 · dura 25 s
Pantalla: `RISKS.md` > matriz y `docs/RESULTADOS.md` > Mitigación de secretos.

> El riesgo más probable y grave de la matriz es que un token del log llegue al dictamen. Medí la redacción en los mismos 14 casos: sin ella, 821 secretos en los logs leídos y 13 de 14 dictámenes con secretos; con ella, cero y cero de 14. En INC-111, el token Bearer ya no sale.

### Escena 15 · video 6:49 · dura 25 s
Pantalla: los dos SBOM, `politicas/` y la línea `gestor-ia-incidentes-v1.0.1.zip: OK`.

> El SBOM sale de cyclonedx para Python y de syft para la imagen de OVMS. La política es configuración: guardia, redacción, herramientas y rutas viven en bloqueada.yaml y no se cambian desde la app; umbral, modo y modelo son ajustables. El paquete se verificó con SHA-256 en carpeta limpia.

### Escena 16 · video 7:14 · dura 20 s
Pantalla: `SOVEREIGNTY.md` > Decisión de liberación.

> Lo libero solo como piloto interno con datos sintéticos, por evidencia y no por confianza: la prueba sin red y el antes y después. Lo que falta para liberarlo: logs reales, integración con tickets, bloquear la salida del contenedor y más velocidad que la CPU.

### Escena 17 · video 7:34 · dura 20 s
Pantalla: `RISKS.md` > Cierre y el enlace al repositorio.

> Dos aprendizajes: el cuello de botella no fueron los pesos, sino el contexto de 4.096 tokens; y las reglas en código atrapan lo que el prompt no garantiza. Una limitación: la latencia en CPU, sin aceleración. El repositorio está en la descripción. Gracias.
