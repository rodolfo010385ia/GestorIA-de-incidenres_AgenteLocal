# MEMORY.md · Memoria compartida del proyecto

Archivo vivo. Lo leen todos los agentes al empezar y lo actualizan al cerrar su turno. Escribe hechos cortos y con fecha. No pegues logs, secretos ni salidas largas.

## Turno actual

| Campo | Valor |
| --- | --- |
| Turno | Cierre (ORQ-15) |
| Feature | Sin turno abierto: ensayar, grabar y entregar (dueño) |
| Agente | — |
| Estado | bloqueado |
| Rama | main |
| Último tag | v1.0.1 |

Estados posibles: `listo para iniciar`, `en curso`, `esperando orquestador`, `bloqueado`.

## Decisiones vigentes

Solo el orquestador agrega o cambia decisiones. Si una feature necesita otra decisión, va a "Pendientes para el orquestador".

| # | Fecha | Decisión | Motivo |
| --- | --- | --- | --- |
| D-01 | 2026-12-11 | Modelo principal Qwen3-4B INT4 (sym, group size 128) en OVMS, en CPU | Cabe en 32 GB con margen; OVMS da API compatible con OpenAI y métricas |
| D-02 | 2026-12-11 | Modelo de comparación Qwen3-1.7B INT4 | Medir calidad contra latencia en la tabla de pruebas |
| D-03 | 2026-12-11 | Conversión y servicio en contenedores Linux (Docker) | OpenVINO 2026 no publica ruedas para Mac Intel |
| D-04 | 2026-12-11 | Estado en SQLite (modo WAL) con FTS5 para runbooks | Un solo archivo local, sin servidor |
| D-05 | 2026-12-11 | Tablero en Streamlit en 127.0.0.1:8501, siguiendo `docs/maqueta/index.html` | La maqueta ya fue aprobada |
| D-06 | 2026-12-11 | El agente solo propone; una persona aprueba | Requisito de la rúbrica y del SDD |
| D-07 | 2026-12-11 | Mitigación medida: redacción de secretos antes del modelo | Antes y después sobre los mismos casos (INC-111 como ejemplo) |
| D-08 | 2026-12-11 | Un solo worktree y una rama `main`, por turnos; tag por cada compuerta | Minimiza conflictos entre agentes de proveedores distintos |
| D-09 | 2026-12-11 | Umbral de confianza 0.70 para revisión humana | Ver SDD, reglas de revisión humana |
| D-10 | 2026-12-11 | Cada turno tiene un agente alterno de otro proveedor (ver `docs/PLAN.md`) | Seguir trabajando si un plan se queda sin capacidad |
| D-11 | 2026-12-12 | El montaje acelera solo las esperas del modelo (`montar.py --acelerar 32` en la toma final; antes 8), con un rótulo de duración real y velocidad | La toma ensayada dura 6:11 y el video daría 10:11, sobre el máximo de 8:00; lo pidió el dueño. El profesor permitió la aceleración (12 dic) |
| D-12 | 2026-12-12 | El límite por llamada al modelo (`ClienteLLM.timeout_s`) sube de 120 a 300 s | En la toma, grabando la pantalla, la llamada pasó de 120 s y INC-101 quedó en `Error` (`APITimeoutError`) |
| D-13 | 2026-12-13 | `.gitguardian.yaml` excluye solo `datos/logs/` del escaneo de secretos | GitGuardian avisó el 12 dic por la llave falsa de `INC-111.log`; esos logs traen secretos inventados a propósito para la redacción. No mover secretos de prueba a otras rutas ni ampliar la exclusión a código o configuración |

## Estado de features

| Feature | Agente | Estado |
| --- | --- | --- |
| F-00 Esqueleto y entorno | OpenAI/Tierra/medio | integrada |
| F-01 Datos sintéticos | Gemini/Neon/medio | integrada |
| F-02 Estado en SQLite | Claude/Sonnet/alto | integrada |
| F-03 Modelo y OVMS | OpenAI/Sol/alto | integrada |
| F-04 Seguridad local | Claude/Opus/alto | integrada |
| F-05 Herramientas del agente | Claude/Sonnet/medio | integrada |
| Compuerta A | Claude/Opus/alto | integrada |
| F-06 Núcleo del agente | OpenAI/Astra/alto | integrada |
| F-07 Auditoría y métricas | Gemini/Hidrogen/medio | integrada |
| Compuerta B | Claude/Opus/alto | integrada |
| F-08 Modos de ejecución | OpenAI/Sol/medio | integrada |
| F-09 Tablero Streamlit | Gemini/Hidrogen/alto | integrada |
| F-10 Pruebas y benchmark | OpenAI/Sol/alto | integrada |
| Compuerta C | Claude/Opus/alto | integrada |
| F-11 Entrega y soberanía | Gemini/Neon/medio | integrada |
| F-12 Guion del video y evidencias | Claude/Haiku/medio | integrada |
| F-13 Ajuste del guion al desarrollo terminado | Claude/Duet | integrada |
| F-14 Script de grabación y narración | OpenAI/Sol/alto | integrada |

Estados: `pendiente`, `en curso`, `en revisión`, `integrada`, `bloqueada`.

## Bitácora de turnos

| Turno | Fecha | Feature | Agente | Resultado | Commits |
| --- | --- | --- | --- | --- | --- |
| T00 | 2026-12-11 | Inicio del repositorio | Claude (preparación) | Archivos de agentes, arquitectura, specs, skills y plan | inicial |
| T01 | 2026-12-11 | F-00 Esqueleto y entorno | OpenAI/Tierra/medio | Bloqueado: falta requirements.txt; pruebas parciales aprobadas | ver git log |
| ORQ-01 | 2026-12-11 | Integración de F-00 | Claude/Sonnet/medio | Integrada: agregó `requirements.txt`, `pythonpath` y exclusión de `*.md` en ruff, formateó con ruff; `make check` en verde (47 pruebas) | ver git log |
| T02 | 2026-12-11 | F-01 Datos sintéticos | Gemini/Neon/medio | Completada y en revisión: 50 apps, 14 incidentes JSON, 14 logs (secretos inventados en 14/14, inyección en INC-107, Bearer en INC-111), 9 runbooks, 48 filas de historial, `esperados.csv`, `datos/README.md` y 7 pruebas en `pruebas/test_datos.py` (54 pruebas en verde) | ver git log |
| ORQ-02 | 2026-12-11 | Integración de F-01 | Claude/Sonnet/medio | Integrada: sin secretos reales, IPs públicas ni correos reales; cambió `logs/` por `/logs/` en `.gitignore`; `make check` en verde (54 pruebas) | ver git log |
| T03 | 2026-12-11 | F-02 Estado en SQLite | Claude/Sonnet/alto | Completada y en revisión: `app/db.py` con las 19 funciones del contrato, `app/esquema.sql` (7 tablas + `runbooks_fts`), `scripts/cargar_datos.py` y `make datos` (50 apps, 14 incidentes `Nuevo`, 48 historial, 14 secciones de runbook); 125 pruebas nuevas en `pruebas/test_db.py` (179 en total, `make check` en verde); cobertura de db.py 99.7 % | ver git log |
| ORQ-03 | 2026-12-11 | Integración de F-02 | Claude/Sonnet/medio | Integrada: sin secretos ni salidas a la red; SQL con parámetros (solo se interpolan nombres de tabla y columnas de listas cerradas); `make check` en verde (179 pruebas). Aceptados los 3 pendientes | ver git log |
| T04 | 2026-12-12 | F-03 Modelo y OVMS | OpenAI/Sol/alto | Convertidos Qwen3-4B y Qwen3-1.7B con INT4 simétrico. Ambos devolvieron `tool_calls` válidos en OVMS 2026.5.0 y escucharon solo en `127.0.0.1:8000`. Hashes y mediciones en `HARDWARE_PLAN.md`. `make check` en verde (188 pruebas); dos pruebas OVMS en vivo aprobadas. | ver git log |
| ORQ-04 | 2026-12-12 | Integración de F-03 | Claude/Sonnet/medio | Integrada: el diff toca solo archivos de la spec; sin secretos ni modelos en git; sin salidas a la red en `app/` (`ClienteLLM` rechaza todo salvo `http` a loopback, sin proxy ni redirecciones; la descarga de la conversión ocurre en un contenedor, fuera de `app/`). Conectó `make ovms` (`MODELO=qwen3-1.7b` opcional) y fijó `httpx2==2.18.1` en `requirements.txt`. `make check` en verde (188 pruebas); prueba OVMS en vivo con el 4B pasa (la del 1.7B se salta si ese modelo no está cargado) | ver git log |
| T05 | 2026-12-12 | F-04 Seguridad local | Claude/Opus/alto | Completada y en revisión: `redactar` (8 tipos, idempotente; 14 logs de 821 redacciones a 0 con detector independiente), guardia de salida en `socket` (bloquea antes del DNS y audita `salida_bloqueada`), `politicas/*.yaml` con validación de llaves cruzadas y rangos; 128 pruebas nuevas sin internet (316 en total, `make check` en verde); prueba OVMS en vivo pasa con la guardia activa | ver git log |
| ORQ-05 | 2026-12-12 | Integración de F-04 | Claude/Sonnet/medio | Integrada: diff solo en archivos de la spec; sin secretos reales ni salidas a la red. Activó la guardia en `app/__init__.py` y `pruebas/conftest.py`. Corrigió un hueco de `redactar` (no detectaba llaves con prefijo como `DB_PASSWORD=` ni llaves entre comillas de JSON) y agregó 6 casos. `make check` en verde (322 pruebas); 14 logs de 821 a 0; prueba OVMS en vivo pasa (1 saltada) | ver git log |
| T06 | 2026-12-12 | F-05 Herramientas del agente | Claude/Sonnet/medio | Completada y en revisión: 5 herramientas, `ESQUEMAS` y `ejecutar` con lista cerrada en `app/herramientas.py`; 54 pruebas nuevas en `pruebas/test_herramientas.py` (376 en total, `make check` en verde) | ver git log |
| ORQ-06 | 2026-12-12 | Integración de F-05 | Claude/Sonnet/medio | Integrada: diff solo en archivos de la spec y `MEMORY.md`; sin red ni secretos; `make check` en verde (376 pruebas); rutas fuera del sandbox, herramienta desconocida y argumento `redactar_texto` rechazados | ver git log |
| T07 | 2026-12-12 | Compuerta A | Claude/Opus/alto | Pasó: 12 hallazgos (ver "Hallazgos de la Compuerta A"), 4 de seguridad corregidos y 2 aceptados como límite; ninguno de seguridad abierto. `make datos` y `make check` en un clon limpio; 29 pruebas nuevas (405 en total, en verde); medición de redacción sigue en 821 → 0; prueba OVMS en vivo pasa. Tag `compuerta-a`; abre T08 (F-06) | ver git log |
| T08 | 2026-12-12 | F-06 Núcleo del agente | OpenAI/Astra/alto | En revisión. Bucle de herramientas, evidencia redactada y acotada, validación, revisión humana y cierre transaccional con métricas. `make check` pasó con 428 pruebas. En OVMS local, INC-101 identificó Portal RH y citó la línea 62. Dictamen válido, estado `Requiere humano` por `severidad`. | b0584c1, 373bd53 |
| ORQ-07 | 2026-12-12 | Integración de F-06 | Claude/Sonnet/medio | Integrada: diff solo en archivos de la spec; sin red ni secretos; agregó el evento de auditoría `dictamen` (F-07 lo exige y no tenía quién lo emitiera). `make check` en verde (429 pruebas); prueba OVMS en vivo de INC-101 pasa | ver git log |
| T09 | 2026-12-12 | F-07 Auditoría y métricas | Gemini/Hidrogen/medio | En revisión: `app/auditoria.py` (`logging` JSONL con redacción y `leer`), `app/metricas.py` (`instantanea`, `resumen_latencias`, `perfil_maquina`) y 12 pruebas nuevas sin Docker. `make check`: ruff OK, 439/441 pruebas pasan (2 previas en `test_db.py` y `test_herramientas.py` asumían `auditoria.registrar` como stub) | ver git log |
| ORQ-08 | 2026-12-12 | Integración de F-07 | Claude/Opus/alto | Integrada: diff solo en archivos de la spec; sin secretos ni red (`metricas` usa el CLI local de Docker con `timeout=1.0`). Actualizó las 2 pruebas que asumían el stub (`test_db.py`, `test_herramientas.py`) y agregó en `conftest.py` un fixture que manda la auditoría de cada prueba a `tmp_path` (antes `make check` escribía 771 líneas en `logs/audit.jsonl` del repositorio). `make check` en verde (442 pruebas) | ver git log |
| T10 | 2026-12-12 | Compuerta B | Claude/Opus/alto | Pasó: INC-101 con el 4B real da Portal RH, línea 62, Alta, `Requiere humano` (severidad) con Wi-Fi encendido (56,3 s y 51,7 s) y apagado (65,7 s, `curl` a internet falla, OVMS solo en `127.0.0.1:8000`). 14 incidentes: app 14/14, severidad 14/14, JSON 14/14, línea 12/14, revisión humana 13/14; p50 62,9 s. Corrigió `metricas.instantanea` (OVMS siempre `None`). 8 hallazgos (ver "Hallazgos de la Compuerta B"). `make check` en verde (443 pruebas). Tag `compuerta-b`; abre T11 (F-08) | ver git log |
| T11 | 2026-12-12 | F-08 Modos de ejecución | OpenAI/Sol/medio | En revisión. Implementados paso, lote por intervalo y piloto con pausa entre incidentes. Recuperación única al inicio y exclusión por base. 11 pruebas nuevas con `ClienteFalso`. `make check` en verde (454 aprobadas, 3 de OVMS deseleccionadas). | 37467a1 y cierre en git log |
| ORQ-09 | 2026-12-12 | Integración de F-08 | Claude/Sonnet/medio | Integrada: diff solo en archivos de la spec y `MEMORY.md`; sin red ni secretos; `make check` en verde (454 pruebas). En vivo con el 4B: se pausó el piloto durante la inferencia de INC-101 (se confirmó el caso), el intervalo lanzado a la vez esperó y tomó INC-102, INC-103 siguió en `Nuevo`, sin ejecuciones abiertas | ver git log |
| T12 | 2026-12-12 | F-09 Tablero Streamlit | Gemini/Hidrogen/alto | En revisión: `app/tablero.py`, `app/estilo.css`, `scripts/iniciar_tablero.sh` y 8 pruebas `AppTest` en `pruebas/test_tablero.py`. Comparado en navegador contra `docs/maqueta/index.html` en noche y día: 0 peticiones externas, controles >= 44 px, contraste corregido. `make check` en verde (462 pruebas, 3 de OVMS deseleccionadas). | ver git log |
| ORQ-10 | 2026-12-12 | Integración de F-09 | Claude/Sonnet/medio | Integrada: diff solo en archivos de la spec y `MEMORY.md`; sin secretos ni URLs externas. Corrigió tres fallos: (1) una imagen Markdown en el texto del modelo o del ticket hacía que el navegador pidiera su URL (reproducido y comprobado corregido); (2) «Cada (s)» no se respetaba: el lote siguiente arrancaba de inmediato; (3) el aviso de pausa en intervalos decía «incidente» y termina el lote. Conectó `make tablero`. En vivo desde la interfaz con el 4B: pausa durante la inferencia (INC-102 confirmado, INC-103 en `Nuevo`) y recuperación de una inferencia cortada. `make check` en verde (464 pruebas) | ver git log |
| T13 | 2026-12-12 | F-10 Pruebas y benchmark | OpenAI/Sol/alto | En revisión. 4B: 14/14 apps, 12/14 líneas exactas, 108,0 s p50, 1,78 tok/s. 1.7B: 6/14 apps, 3/14 líneas exactas, 64,2 s p50, 2,90 tok/s. INC-101: 3/3 dictámenes idénticos. Mitigación sobre 14 casos: dictámenes con secretos 13 → 0. `make check` en verde (471 pruebas, 8 deseleccionadas) y 5 verificaciones en vivo o de artefactos de OVMS aprobadas. | b8ee1bf y cierre en git log |
| ORQ-11 | 2026-12-12 | Integración de F-10 | Claude/Opus/alto (dentro de T14) | Integrada: diff en archivos de la spec, `MEMORY.md` y `Makefile` (objetivo `bench`, autorizado por el dueño); `subprocess` solo en pruebas `ovms` (`docker inspect`, `lsof`); sin secretos ni URLs nuevas. Resolvió los 2 pendientes: cifras del triage completo en `HARDWARE_PLAN.md`; INC-110 queda como límite aceptado (ver G-C). `make check` en verde (471 pruebas, 8 deseleccionadas) | ver git log |
| T14 | 2026-12-12 | Compuerta C | Claude/Opus/alto | Pasó: cada criterio de aceptación del SDD y cada fila de la trazabilidad tienen evidencia o tarea (ver "Compuerta C"). Clon limpio: `make setup` (35 s), `make datos`, `make check` (471) y `make tablero` en `127.0.0.1:8501`; INC-101 con el 4B: Portal RH, línea 62, Alta, `Requiere humano`, 126,5 s; aprobado desde el tablero con `salidas/INC-101.json`; guardia y auditoría sin secretos. 13 hallazgos, ninguno de seguridad abierto; corrección pequeña en `HARDWARE_PLAN.md` (cifras de F-10). Tag `compuerta-c`; abre T15 (F-11) | ver git log |
| T15 | 2026-12-12 | F-11 Entrega y soberanía | Gemini/Neon/medio | En revisión: `README.md`, `SOVEREIGNTY.md` (8/12 locales, piloto interno sintético), `RISKS.md` (matriz con mitigación 821 → 0 y 13/14 → 0/14, límites aceptados, 2 aprendizajes y 1 limitación), `sbom/python.cdx.json` (`cyclonedx-py` 9.0.2, 74 componentes), `sbom/ovms.cdx.json` (`syft` 1.57.2, 7.022 componentes sobre `openvino/model_server:2026.5.0`) y `scripts/empaquetar.sh`. Instalación limpia desde ZIP verificado con SHA-256 completada en 57 s (`make setup`, `make datos`, `make check` con 471 pruebas en verde); `git ls-files` limpio y `git grep` sin secretos reales | d6a7c52, 00feb3d y cierre en git log |
| ORQ-12 | 2026-12-12 | Integración de F-11 | Claude/Sonnet/medio | Integrada: diff en archivos de la spec y `MEMORY.md`; sin secretos ni rutas personales (incluidos ambos SBOM); `make check` 471 en el repo y 471 en el ZIP de `e6389c3` descomprimido (con el `.venv` del repo). Corrigió: `SOVEREIGNTY.md` decía que OVMS solo habla por loopback y el contenedor tiene ruta de salida (red `bridge`); `RISKS.md` anota ese límite y que no hubo escaneo de vulnerabilidades; en `README.md`, verificación del hash, ejemplo de empaquetado, Linux sin probar y capturas pendientes. Abre T16 (F-12) | ver git log |
| T16 | 2026-12-12 | F-12 Guion del video y evidencias | Claude/Haiku/medio (alterno, en Claude Duet) | En revisión: `docs/GUION_VIDEO.md` con 17 escenas en 5 secciones (1:00, 1:30, 2:00, 1:30, 1:30 = 7:30), toma continua de las escenas 7 a 13 (2:30 a 6:00) y cifras solo de `docs/RESULTADOS.md`, `HARDWARE_PLAN.md`, `SOVEREIGNTY.md` y `RISKS.md`; narración de 993 palabras (7:06 a 140 ppm). `docs/EVIDENCIAS.md` con 41 evidencias con casillas, trazabilidad con cada punto de Excelente, preparación y por verificar. `make check`: ruff en verde, 470/471 (la prueba IPv6 de la guardia falla por falta de IPv6 en el contenedor; solo cambiaron documentos) | ver git log |
| ORQ-13 | 2026-12-12 | Integración de F-12 | Claude/Sonnet/medio | Integrada: diff en `docs/`, la spec y `MEMORY.md`; sin secretos ni URLs; `make check` 471 en la Mac (incluida la prueba IPv6). Corrigió en la narración: atribuía pérdidas a la compresión sin haber medido el modelo sin comprimir, decía que el modelo decide leer el incidente y el log (los precarga el programa) y «nada cruza a internet»; ahora 1009 palabras. Verificó que el enlace a `modelos/` monta en Docker. Alineó la toma a escenas 7 a 13 en F-13 y en los prompts T17 y T18. Abre T17 (F-13) | ver git log |
| T17 | 2026-12-12 | F-13 Ajuste del guion al desarrollo terminado | Claude/Duet | En revisión: `docs/GUION_VIDEO.md` final, igual al Claude Doc del canal: 17 escenas, 7:30 (1:00, 1:30, 2:10, 1:20, 1:30), toma de las escenas 7 a 13 en 3:30 (2:30 a 6:00), narración de 951 palabras (6:48 a 140 ppm), sin `[MEDIR]`, `[AJUSTAR]`, `[LEER EN PANTALLA]` ni `[VERIFICAR EN ENSAYO]`. Nuevas secciones «Presupuesto de la toma», «Línea de tiempo de la toma» (29 filas con t, tipo, acción literal y lo que se dice) y «Narración por escena». Ajustes a la app real: barra lateral del tablero por nombre, sin «Ver log» en la escena 10, Wi-Fi con `networksetup` antes de `lsof` para que el segundo INC-101 corra mientras se muestran puertos, guardia y auditoría; `perfil_maquina.sh` dentro de la toma; README y RESULTADOS en pestañas precargadas; latencias en pantalla, no en voz. `docs/EVIDENCIAS.md` alineado. `make check`: 470/471 (la prueba IPv6 falla por falta de IPv6 en el contenedor) | ver git log |
| ORQ-14 | 2026-12-12 | Integración de F-13 | Claude/Sonnet/medio | Integrada: diff en los archivos de la spec y `MEMORY.md`; sin secretos ni URLs externas; `make check` 471 en la Mac; interfaz Wi-Fi `en0` confirmada. Corrigió dos frases de la narración: «en la toma no se descarga nada» (`make setup` consulta PyPI) y la razón de convertir en Docker; 954 palabras. El Claude Doc del canal conserva las frases anteriores: manda el repo. Abre T18 (F-14) | ver git log |
| T18 | 2026-12-12 | F-14 Script de grabación y narración | OpenAI/Sol/alto | En revisión. Automatización de Terminal, Chromium y Wi-Fi con CSV y montaje por escenas. Ensayo en la Mac sin carga ajena: 28/28 acciones, 371,459 s, desfase máximo de 0,797 s al descontar las esperas de dictamen. INC-101: 165,796 s y 81,553 s, ambas corridas con línea 62 y Portal RH. Montaje sintético H.264/AAC de 454 s y `make check` en verde (491 pruebas). Pendientes la toma real sin red y el montaje de entrega. | 3496a71, 7e0662c, 27ef6d8 y cierre en git log |
| ORQ-15 | 2026-12-12 | Integración de F-14 | Claude/Sonnet/medio | Integrada: diff en los archivos de la spec y `MEMORY.md`; sin secretos; la toma solo usa loopback; `make check` 491 en la Mac. Quedan sin cumplir dos criterios que dependen de la toma real (Wi-Fi físico y mp4 de 5 a 8 min). Alineó `GUION_VIDEO.md` y `EVIDENCIAS.md` con las copias locales y las ruedas. Proyecto cerrado para agentes | ver git log |
| ORQ-16 | 2026-12-12 | Aceleración de las esperas en el montaje | Claude/Sonnet/medio | `montar.py` con `--acelerar` y `--vista-previa`; probado con un video sintético y el CSV del ensayo: 470,9 s con rótulo visible; `make check` 494 en la Mac | ver git log |
| ORQ-17 | 2026-12-12 | Release v1.0.0 | Claude/Sonnet/medio | A petición del dueño: tag `v1.0.0` sobre 1334b98, release en GitHub y descarga verificada en `~/demo-limpia`; `make check` 494 | ver git log |
| ORQ-18 | 2026-12-12 | Release v1.0.1 | Claude/Sonnet/medio | A petición del dueño: D-12 (contrato, código y prueba), espera del script a 600 s, nombres del ZIP a v1.0.1; `make check` 494; release publicado | ver git log |
| ORQ-19 | 2026-12-12 | Comprobación sin red en la toma | Claude/Sonnet/medio | La toma real paró en `repetir_datos`: en macOS `route -n get` termina con 0 aunque no haya ruta. `grabar.py` ahora lee la salida tras apagar el Wi-Fi; `make check` 496. No cambia `app/` ni requiere release | ver git log |
| ORQ-20 | 2026-12-12 | Navegador legible en la toma | Claude/Sonnet/medio | A petición del dueño: Chromium a pantalla completa con zoom 140 %, puntero dibujado y marca en cada clic; `make check` 496; probado contra un tablero con base aparte | ver git log |
| ORQ-21 | 2026-12-12 | Toma final grabada y límite de aceleración | Claude/Sonnet/medio | Toma completa en `ok` (CSV 182122, 541,5 s). Con 8x el video daría 8:23; `montar.py` admite hasta 32x y con ese valor queda en 7:54. El cero del CSV cae cerca del segundo 33,3 de la grabación del escritorio | ver git log |
| ORQ-23 | 2026-12-12 | Pantallas de las escenas 1 a 6 | Claude/Sonnet/medio | `video/escenas.py` recorre las pantallas con los tiempos del guion; capturas del navegador revisadas; la parte de Terminal y Monitor de Actividad no se ha ejecutado. `docs/GUION_VOZ.md` (ORQ-22) tiene el guion de voz ajustado a la toma | ver git log |
| ORQ-24 | 2026-12-12 | Escenas 1 a 6 grabadas y unidas | Claude/Sonnet/medio | `video/salida/base.mov` = grabación del escritorio de las 7.25 p.m. desde 12,5 s (150 s) + la de las 6.21 p.m. desde 33,3 s (541,6 s) + 90 s en negro para las escenas 14 a 17. Vista previa de 473,7 s. Faltan 14 a 17 y las voces | ver git log |
| ORQ-25 | 2026-12-12 | Pantallas de las escenas 14 a 17 | Claude/Sonnet/medio | `video/escenas.py --cierre` (90 s); capturas del navegador revisadas; falta grabarlo y unirlo en lugar del tramo en negro de `base.mov`; `make check` 498 | ver git log |
| ORQ-26 | 2026-12-12 | Video mudo completo | Claude/Sonnet/medio | Escenas 14 a 17 grabadas (7.55 p.m., cero en 20,5 s) y unidas en `video/salida/base.mov`; `vista-previa.mp4` de 473,8 s con las 17 escenas, sin tramos en negro. Faltan las voces | ver git log |
| ORQ-27 | 2026-12-12 | Capturas de evidencia y cierre del video | Claude/Sonnet/medio | 18 capturas en `docs/capturas/` recortadas de las grabaciones, enlazadas desde el README; columna de usuario de `lsof` tapada. El profesor permitió acelerar las esperas del modelo. El video final con voz lo montó el dueño (7:54, fuera de git) | ver git log |

## Hallazgos de la Compuerta A (T07, 2026-12-12)

Estados: `corregido` (con commit y pruebas), `aceptado` (límite conocido, con su mitigación; va a `RISKS.md` en F-11), `anotado` (regla o tarea para otro turno), `por verificar` (en la Mac).

| # | Tipo | Hallazgo | Estado |
| --- | --- | --- | --- |
| H-01 | Seguridad | `redactar` dejaba pasar `Authorization: Basic`, `clave=`, `PGPASSWORD=` (prefijo pegado), valores entre comillas con espacios (de `"Hola 123"` salía `123`), `redis://:clave@host`, bloques PEM y llaves `sk_live_`, `glpat-`, `AIza` y `AccountKey` | corregido en `app/redaccion.py` (e0e809b); 15 casos nuevos y 4 negativos (`Basic authentication`, `clave de idempotencia`, `max_tokens=`); los 14 logs siguen en 821 → 0 |
| H-02 | Seguridad | `revisar_logs` redacta línea por línea: el cuerpo de un PEM partido en varias líneas se habría filtrado | corregido en `app/herramientas.py` (e0e809b), también si `desde` cae a mitad del bloque |
| H-03 | Seguridad | La guardia no envolvía `socket.sendmsg`: un datagrama UDP con dirección salía | corregido en `app/guardia_red.py` (e0e809b) con prueba |
| H-04 | Seguridad | `acciones_bloqueadas` solo comparaba frases exactas: "Reinicia producción", "reiniciar el servicio en producción", "eliminar los registros", "borrar todos los datos", "desactiva la guardia" y "rotar las credenciales" no se marcaban | corregido (e0e809b): ignora artículos y conjugación y admite hasta 3 palabras intermedias; 5 términos nuevos en `politicas/bloqueada.yaml`; 12 casos. Ahora también marca la línea del runbook "reiniciar servicios en producción" y "Se anuló el lote" del historial (correcto) |
| H-05 | Seguridad | La guardia vive en el proceso: no cubre `_socket` (C) ni subprocesos | aceptado: `app/` no tiene `subprocess`, `eval` ni red; las herramientas son lista cerrada; OVMS solo en `127.0.0.1`; la evidencia de red se toma con el Wi-Fi apagado |
| H-06 | Seguridad | Un token suelto, sin llave ni prefijo conocido (`token abc123…`), no se redacta | aceptado: detectarlo por entropía redactaría hashes de commit, que la spec exige conservar |
| H-07 | Contrato | Ningún log cabe en el contexto: INC-101 completo da 6,792 tokens (OVMS lo rechaza) y `ESQUEMAS` ~800 | anotado: reglas de presupuesto para F-06 en `docs/ARCHITECTURE.md` > `app/agente.py` (e779ac2) |
| H-08 | Contrato | El orden de `motivo`, qué pasa al agotar pasos, qué es `lineas_log` y el `motivo` de una falla no estaban escritos | anotado en `docs/ARCHITECTURE.md` y en el comentario de `app/esquemas.py` (e779ac2), sin cambiar firmas, alineado con la spec de F-06 |
| H-09 | Pruebas | `ClienteFalso` no tenía `modelo` (F-06 lo necesita para `Ejecucion.modelo`) | corregido en `pruebas/dobles.py` (2cd4442); además guarda `llamadas` para revisar lo que se mandó al modelo |
| H-10 | Entorno | El contenedor de OVMS murió con un prompt de ~4,000 tokens (`--rm` borró sus logs). La VM de Docker tiene 8 GB y la comparten 22 contenedores de otros proyectos; con ~1,000 tokens el pico fue 2.9 GiB | por verificar en la Mac; se reinició con `scripts/iniciar_ovms.sh` y la prueba en vivo pasa |
| H-11 | Entorno | Prellenado en CPU a ~45 tokens/s: ~22 s de primer token con ~1,000 tokens. Seis vueltas con contexto lleno pueden tardar minutos | anotado para F-06 (precargar `leer_incidente` y `revisar_logs`) y F-10 (medir) |
| H-12 | Evidencia | Además de OVMS (`127.0.0.1:8000`), escuchan en `*` los puertos 54321-56324 (Supabase de otros proyectos) y 5000/7000 (Receptor AirPlay de macOS): saldrían en el `lsof` del video | por verificar en la Mac antes de grabar |

## Hallazgos de la Compuerta B (T10, 2026-12-12)

Corridas con Qwen3-4B INT4 en OVMS 2026.5.0 (CPU), `estado.db` reiniciado con `scripts/cargar_datos.py --reiniciar`, política vigente (`max_pasos` 6, umbral 0.70). Fuente: script de corrida fuera del repo que llama `run_incidente` y muestrea `docker stats ovms` y `psutil` cada ~2 s. Con 22 contenedores de Supabase de otros proyectos activos.

| # | Tipo | Hallazgo | Estado |
| --- | --- | --- | --- |
| HB-01 | Demo | INC-101 de punta a punta: `leer_incidente` → `revisar_logs` → `proponer_accion`; dictamen Portal RH, línea 62, Alta, confianza 0.95, `Requiere humano` por `severidad`. Wi-Fi encendido: 56,3 s (TTFT 6,6 s) y 51,7 s. Wi-Fi apagado (`networksetup` Off, sin ruta por defecto, `curl https://example.com` falla, `lsof` solo `127.0.0.1:8000`): mismo dictamen en 65,7 s (TTFT 30,9 s). Auditoría por corrida: 2 `transicion`, 3 `herramienta`, 1 `dictamen`, 0 `salida_bloqueada` | cumple |
| HB-02 | Calidad | 14 incidentes, una corrida contra `datos/esperados.csv`: app 14/14, severidad 14/14, JSON válido 14/14, línea exacta 12/14 (13/14 con ±3), revisión humana 13/14. Fallas: INC-102 cita la 70 (timeout del PAC) en vez de la 71 (HikariPool agotado), causa equivocada; INC-110 responde "no está en el log" (ver HB-03); INC-109 (Media, confianza 0.8) no va a humano y se esperaba que sí | anotado para F-10 |
| HB-03 | Agente | INC-110: la causa está en una línea INFO (`cache=HIT age=79211 ttl=86400`, línea 49) y `_resumir` de `app/agente.py` solo envía líneas ERROR/WARN y sus vecinas: el modelo nunca la vio y contestó honestamente sin cita. Ajuste propuesto: si sobra presupuesto (2,000 caracteres) tras errores y avisos, completar con el resto de las líneas en orden. No se aplicó en G-B porque es un solo caso y cambia la evidencia de los 14; es el candidato a "caso fallido con su ajuste" (antes y después sobre los 14) | propuesto para F-10 |
| HB-04 | Agente | En 14/14 el modelo pasó directo a `proponer_accion`: nunca llamó `buscar_kb` ni `consultar_historial`, aunque el prompt lo sugiere. Los aciertos no dependen de eso; forzar el runbook sumaría una vuelta (~15 a 40 s) y pondría el p50 cerca del límite de RNF-05 | aceptado; F-10 lo mide si quiere mostrar el runbook en la demo |
| HB-05 | RNF-05 | Latencia del incidente completo (14 casos): p50 62,9 s, p95 93,8 s, máximo 102,1 s (INC-108), 15,2 min en total. TTFT p50 14,5 s; dos casos a ~41 s por el prellenado de un contexto grande. Tasa efectiva 2,7 tokens/s (incluye prellenado) | cumple el p50 ≤ 90 s |
| HB-06 | RNF-06 | OVMS: pico de 3,58 GiB (≤ 6 GB, cumple). RAM disponible de macOS: mínimo 11,78 GB en los 14 y 11,88 GB sin Wi-Fi; no llega a 16 GB con los contenedores de otros proyectos encendidos (ya visto en F-03 y H-10). Sin caídas de OVMS: el límite de ~5,800 caracteres de F-06 basta | por verificar en la Mac sin los otros contenedores |
| HB-07 | Métricas | `metricas.instantanea()` siempre daba `ovms: None`: `docker stats --no-stream` tarda 1,1 a 2,1 s en esta Mac y el `timeout` era 1,0 s. El panel de máquina nunca habría mostrado OVMS | corregido (4cc9379): la lectura va en un hilo con `timeout` 5 s; `instantanea` espera hasta 1 s y, si no llega, devuelve la última. La primera llamada puede dar `None`; las siguientes muestran ~3,5 GB. Prueba nueva |
| HB-08 | Pruebas | `make check` escribía 771 líneas de pruebas en `logs/audit.jsonl` del repositorio (se habrían visto en el video) | corregido (eb24ee3): fixture autouse en `pruebas/conftest.py`; las líneas viejas quedaron en `logs/audit.pruebas-previas.jsonl` (fuera de git) |

Correcciones pequeñas de G-B fuera de la spec, anotadas: `app/metricas.py`, `pruebas/test_metricas.py` (HB-07); `pruebas/conftest.py`, `pruebas/test_db.py`, `pruebas/test_herramientas.py` (ORQ-08, HB-08). Sin cambios al prompt ni a los límites: ninguna falla fue sistemática.

## Compuerta C: evidencia contra la rúbrica y el SDD (T14, 2026-12-12)

Revisión del repositorio en `0e055fe`. Fuentes: clon limpio en una carpeta temporal (`git clone`, `make setup` en 35 s, `make datos`, `make check` con 471 pruebas), INC-101 con el 4B real desde ese clon por `modos.un_paso` (el mismo camino que «Siguiente»), tablero del clon en el navegador, `lsof`, `git grep` y el detector de `scripts/contar_secretos.py`.

**Criterios de aceptación del SDD**

| Criterio | Evidencia | Estado |
| --- | --- | --- |
| Instala desde el README en carpeta limpia y el tablero abre en 127.0.0.1:8501 | Clon limpio: `make setup`, `make datos`, `make check` y `make tablero` funcionan; salud `ok`, `lsof` solo `127.0.0.1:8501`, 0 peticiones fuera de `127.0.0.1:8501` en el navegador. El README todavía no trae los pasos | parcial: F-11 escribe la instalación |
| INC-101 da dictamen válido con Wi-Fi encendido y apagado | Encendido (G-C, clon limpio): Portal RH, línea 62, Alta, confianza 0,95, `Requiere humano` por `severidad`, 126,5 s (TTFT 79,3 s). Aprobado desde el tablero: `salidas/INC-101.json` con decisión, revisor y hora, y la transición en la auditoría. Apagado: G-B HB-01 (65,7 s, mismo dictamen) | cumple; el Wi-Fi apagado se repite en el video (F-14) |
| Solo 127.0.0.1 en puertos y la guardia bloquea la salida | Gestor: `127.0.0.1:8000` (OVMS) y `127.0.0.1:8501`. `scripts/prueba_salida.py` desde el clon: `salida_bloqueada` a `prueba-salida.invalid:443`. Ajenos al gestor en `*`: Supabase (54321-56327), Control Center 5000/7000 (AirPlay) y `rapportd` | cumple para el gestor; limpiar los ajenos antes de grabar (HC-04) |
| Redacción deja en cero los secretos de los 14 casos | `docs/RESULTADOS.md`: 821 → 0 en logs, dictámenes 13/14 → 0/14. G-C: 0 en `logs/*.jsonl` (4 archivos, 868 líneas), `salidas/*.json`, `estado.db` y la auditoría del clon | cumple |
| Tabla de 4 categorías, reproducibilidad y caso fallido | `docs/RESULTADOS.md` (3/3 idénticos en INC-101, INC-110 antes y después); `pytest -m ovms pruebas/test_casos.py`: 3 pasan y 1 se salta (tablero apagado) | cumple |
| `HARDWARE_PLAN.md`, `SOVEREIGNTY.md`, `RISKS.md`, `env_example` y SBOM | Existen `HARDWARE_PLAN.md` y `env_example`; faltan `SOVEREIGNTY.md`, `RISKS.md` y `sbom/*.cdx.json` | F-11 |
| Video de 5 a 8 minutos en el orden de las 5 secciones | Sin guion todavía | F-12, F-13, F-14 |

**Trazabilidad con la rúbrica**

| Sección | Criterio Excelente | Evidencia hoy | Falta y quién |
| --- | --- | --- | --- |
| 1 Problema | Situación, brecha, impacto, afirmación «inferencia local, offline-capable» | SDD > Problema | Decirlo en el guion (F-12) |
| 1 Problema | Perfil de la Mac | `scripts/perfil_maquina.sh`, `HARDWARE_PLAN.md`, panel «La máquina» del tablero (visto en G-C) | Monitor de Actividad en la toma (F-12, F-14) |
| 2 Diseño | Recorrido de una solicitud por el diagrama | Diagrama mermaid numerado en SDD > Arquitectura | Mostrarlo renderizado (F-12) |
| 2 Diseño | Modelo, precisión, runtime, dispositivo; model card; conversión; tamaño antes y después | `HARDWARE_PLAN.md` (comando `optimum-cli`, 7,52 → 2,13 GiB, SHA-256 verificado en vivo) | Model card de Hugging Face en pantalla: requiere red, grabarla antes de apagar el Wi-Fi (F-12) |
| 2 Diseño | Estimación de memoria y opción en la nube | `HARDWARE_PLAN.md` > Memoria y latencia y > Alternativa de infraestructura | — |
| 3 Demo | Una toma: README, INC-101, dispositivo y latencia | Funciona de punta a punta desde un clon limpio (G-C) | README (F-11); toma y pantalla dividida (F-14) |
| 4 Evidencia | Puertos, red restringida, auditoría JSON | Ver criterios arriba; `logs/audit.jsonl` una línea JSON válida por evento | Wi-Fi apagado en la toma; limpiar puertos ajenos (F-14) |
| 4 Evidencia | Tabla de 4 categorías, reproducibilidad, caso fallido, 8 de 12 | `docs/RESULTADOS.md` | — |
| 5 Riesgos | Mitigación con antes y después en los mismos casos | `docs/RESULTADOS.md` > Mitigación de secretos | — |
| 5 Riesgos | SBOM, paquete verificado, `SOVEREIGNTY.md` con decisión | No existen | F-11 |
| 5 Riesgos | Política como configuración | `politicas/bloqueada.yaml` y `politicas/ajustable.yaml` | Mostrarlos (F-12) |
| 5 Riesgos | 2 aprendizajes y 1 limitación | No escritos | F-11 (`RISKS.md`) y F-12 |
| Entrega | Repositorio público con README, `env_example` y SBOM, sin modelos ni secretos | Repositorio `PUBLIC` en GitHub; `git ls-files -ci` vacío; ningún modelo, `.env`, `estado.db`, `logs/` ni `salidas/` en todo el historial | README y SBOM (F-11); enlace en la portada del Formato_Reporte_U5 (dueño) |

**Hallazgos**

| # | Tipo | Hallazgo | Estado |
| --- | --- | --- | --- |
| HC-01 | Integración | F-10 integrada en ORQ-11 (`0e055fe`) | corregido |
| HC-02 | RNF-05 | Latencia del 4B por encima de 90 s: 108,0 s p50 en F-10 y 126,5 s (TTFT 79,3 s) en INC-101 de G-C, contra 62,9 s en G-B. La diferencia coincide con los 22 contenedores ajenos activos (OVMS a 1.442 % en `docker stats`) | anotado: F-14 mide con los contenedores ajenos detenidos; si no baja de 90 s, F-11 la declara como la limitación en `RISKS.md` (el SDD lo permite) |
| HC-03 | RNF-06 | RAM disponible del host < 16 GiB con los contenedores ajenos (10,75 GiB en F-10) | por verificar en la Mac (F-14) |
| HC-04 | Evidencia | `lsof -iTCP -sTCP:LISTEN` muestra en `*` Supabase (54321-56327), Control Center 5000/7000 y `rapportd`; en loopback, otras apps (Ollama, editores) | por verificar antes de grabar: detener Supabase, apagar Receptor AirPlay y Handoff, cerrar apps ajenas (F-14) |
| HC-05 | Entrega | README sin pasos de instalación; SBOM, `SOVEREIGNTY.md`, `RISKS.md` y `scripts/empaquetar.sh` no existen | F-11 |
| HC-06 | Entrega | `syft` y `cyclonedx-py` no están instalados y `cyclonedx-bom` no está en `requirements.txt` | anotado en Pendientes para F-11 |
| HC-07 | Privacidad | 48 commits llevan como autor el correo personal del dueño y el repositorio ya es público | decisión del dueño; no se reescribe historia (regla de `AGENTS.md`) |
| HC-08 | Seguridad | `git grep` con los patrones de redacción: todas las coincidencias son casos de prueba marcados como `demo`/`Ficticio` en `pruebas/`, código de `app/redaccion.py` o documentación; sin correos reales ni IPv4 públicas; 0 secretos en auditoría, `salidas/` y `estado.db` | cumple |
| HC-09 | Demo | El modelo no llama `buscar_kb` (HB-04; también en G-C): el guion no debe decir «qué runbook eligió» | anotado para F-12 |
| HC-10 | Demo | Con la ventana a 1024 px, los botones Aprobar, Corregir, Rechazar y Ver log se ven cortados («A…», «C…») | anotado: grabar con la ventana a 1280 px o más y comprobarlo en el ensayo (F-14) |
| HC-11 | Evidencia | `docker stats` da más de 1.600 % de CPU (escala de Docker Desktop); no usarlo como utilización física | anotado para F-12: mostrar el Monitor de Actividad |
| HC-12 | Agente | INC-110 sin cita (la causa está en una línea INFO que el compactador no envía) | aceptado: límite para `RISKS.md` (F-11) |
| HC-13 | Entrega | El nombre del repositorio en GitHub dice «incidenres» | decisión del dueño antes de F-11 (cambia los enlaces del README) |

El Wi-Fi no se apagó en G-C: apagarlo corta la sesión del agente evaluador. La evidencia es HB-01 (G-B) y se repite en la toma (F-14).

**Lista para F-11 (T15)**

- README: requisitos, descarga y conversión del modelo, `make setup`, `make datos`, `make ovms`, `make tablero`, `make check`, `make bench`, estructura y licencias. Se probó que esos comandos bastan en un clon limpio. Capturas en `docs/capturas/`.
- SBOM: `sbom/python.cdx.json` y `sbom/ovms.cdx.json` (ver HC-06).
- `scripts/empaquetar.sh` con zip, `.sha256` y comprobación de que no entren modelos, `.env`, llaves ni logs.
- `SOVEREIGNTY.md`: 8 de 12 componentes, qué sale (descargas y telemetría), quién controla cada pieza, bloqueado y ajustable, y decisión de liberación (piloto interno solo con datos sintéticos).
- `RISKS.md`: matriz del SDD con la mitigación medida (821 → 0, 13/14 → 0/14), la latencia (HC-02), INC-110 (HC-12), una sola pestaña del tablero, H-05, H-06 y H-10; 2 aprendizajes y 1 limitación.

**Lista para F-12 (T16) y la grabación**

- Guion en el orden y tiempos del SDD con las cifras reales de `docs/RESULTADOS.md` y `HARDWARE_PLAN.md`, sin afirmar elección de runbook (HC-09) ni CPU de `docker stats` como física (HC-11).
- Model card y descargas grabadas antes de apagar el Wi-Fi; INC-101 repetido sin red, `ping -c 1 1.1.1.1` fallido y `scripts/prueba_salida.py`.
- Preparación: HC-02, HC-03, HC-04 y HC-10; base de datos limpia con `scripts/cargar_datos.py --reiniciar`; `politicas/ajustable.yaml` en `modo: pasos`, `lote: 1`, 0.70 y `qwen3-4b`.

## Pendientes para el orquestador

- Dueño, antes de grabar: confirmar con el profesor que la aceleración rotulada de las esperas (D-11) cuenta como una sola toma. Si no, hay que recortar 2:11 de otra forma.
- Resuelto en ORQ-15: `playwright==1.57.0` y `markdown-it-py==4.0.0` quedan solo en `video/requirements-video.txt`; no entran a `requirements.txt` ni al SBOM de la app.
- Dueño: Mailpit (`supabase_inbucket_mazda-posventa-agent`, ajeno a este proyecto) sigue detenido desde el ensayo porque una conexión de macOS ocupaba el puerto 54324.
- Resuelto en ORQ-14: `make check` pasa en la Mac (471).
- Resuelto en ORQ-13: `make check` pasa en la Mac (471); la prueba IPv6 no se cambia. La toma queda en escenas 7 a 13, hasta 3:30, en la spec F-13 y los prompts T17 y T18.
- Resuelto en ORQ-18: el release vigente es `v1.0.1` (`v1.0.0` queda publicado, con el límite de 120 s). Si cambia el código, hace falta una versión nueva (no se mueve el tag).
- Resuelto en T15 (F-11, HC-06): `cyclonedx-bom==9.0.2` ya estaba fijado en `requirements.txt` y el dueño instaló `syft 1.57.2` con Homebrew; ambos SBOM (`sbom/python.cdx.json` y `sbom/ovms.cdx.json`) quedaron generados y versionados sin tocar `requirements.txt`.
- Resuelto en T15 (F-11, HC-13): el dueño confirmó mantener la URL actual (`GestorIA-de-incidenres_AgenteLocal`) y enlaces relativos en `README.md`. Queda pendiente de decisión del dueño solo HC-07 (correo personal en commits previos; no se reescribe historia) y crear el tag/release final en GitHub (por ejemplo `v1.0.0`) ejecutando `scripts/empaquetar.sh v1.0.0` para subir el `.zip` y `.sha256` de `dist/`.

- Resuelto en ORQ-11: `HARDWARE_PLAN.md` > Memoria y latencia tiene las cifras del triage completo de F-10 (4B 108,0 s p50, 3,27 GiB en OVMS, 10,75 GiB libres en el host) junto a las de G-B.
- Resuelto en ORQ-11: el compactador no se cambia antes de la entrega (cambiaría la evidencia de los 14 casos ya medidos). INC-110 sin cita queda como límite aceptado para `RISKS.md` (F-11); la validación de cita sí rechaza una línea inventada.

- Resuelto en ORQ-10: `make tablero` ejecuta `scripts/iniciar_tablero.sh`.
- Resuelto en ORQ-09: F-08 no pidió cambios de contrato, decisiones ni dependencias.

- Resuelto en ORQ-08: las 2 pruebas que asumían `auditoria.registrar` como stub ya prueban la auditoría real; `test_log_con_inyeccion` reemplaza `registrar` por un no-op porque la auditoría lee `.env` (configuración) y escribe `logs/audit.jsonl`, que no son lecturas de herramientas.
- Resuelto en ORQ-07: sin dictamen, el motivo queda en `nota` del evento `transicion`; F-07 debe guardarlo y devolverlo en `leer` para que el tablero distinga `json_invalido` de `error`.

- Resueltos en ORQ-05: la guardia se activa en `app/__init__.py` (siempre, sin leer políticas, para no quedar apagada por un YAML ausente) y en `pruebas/conftest.py`; se confirma `acciones_bloqueadas`; se aceptan los validadores de `Politicas` y `guardia_activa()`.
- Resueltos en ORQ-04: `make ovms` ejecuta `scripts/iniciar_ovms.sh $(MODELO)`; `httpx2==2.18.1` queda fijado en `requirements.txt` (`app/llm.py` lo importa directo; antes solo llegaba como dependencia de `openai`).
- Resueltos en ORQ-03: el cambio de `Makefile` (objetivo `datos`) queda aceptado; la cola se ordena por id (INC-101 abre el recorrido del video); `kpis` devuelve `por_estado`, `total`, `bandeja_humana` y `requieren_humano` (si F-09 necesita otras claves, lo anota aquí).

## Notas para el siguiente turno

- Orden: detener contenedores ajenos, `python video/grabar.py verificar`, `reiniciar` (borra `estado.db`, `logs/audit.jsonl` y salidas de demo), `ensayo`, `grabar`, `montar.py --vista-previa --acelerar 8`, narrar sobre la vista previa y `montar.py --narracion ... --acelerar 8` (ver `video/README.md`).
- Falta comprobar en la toma real que el Wi-Fi se apaga y se restaura, también con Ctrl+C.
- El ZIP de la escena 7 ya está en `~/demo-limpia`. Cada toma descomprime ahí: mueve la carpeta `gestor-ia-incidentes` antes de repetir.
- Faltan el MOV base (escenas 1–6, toma, 14–17) y 17 audios `escena-NN.m4a`; la narración sale de `docs/GUION_VIDEO.md`, no del Claude Doc.
- Falta `docs/capturas/` según `docs/EVIDENCIAS.md`.

Notas acumuladas de turnos anteriores:

- F-09 (diferencias aceptadas respecto a `docs/maqueta/index.html`, validadas lado a lado en navegador):
  - El panel izquierdo (`Ahora mismo`) refresca con `@st.fragment(run_every=3)` en lugar de `1` s para evitar que `docker stats` (~1–2 s) trabe la interfaz.
  - Los filtros de estado usan `st.selectbox` + campo de búsqueda y las filas de incidentes usan columnas Streamlit con botones nativos (`INC-101`, `Ver log`) para garantizar >= 44 px y navegación por teclado (en lugar de `<table>` HTML con píldoras).
  - La maqueta muestra 7 KPIs con `Latencia promedio`; el tablero muestra 8 tarjetas alineadas con `Estado` y `metricas.resumen_latencias` (`Latencia p50`), además de selector `Modelo activo` en el sidebar, inputs `Cada (s)` / `Incidentes por intervalo` visibles (deshabilitados fuera de `intervalos`), bloque `Última respuesta` con `p50 / p95` y botón de copiar nativo de `st.code` en lugar del botón `Copiar log` de la maqueta.
  - En Streamlit aparece su barra superior nativa (`Deploy`/`⋮`), y en modo día el ícono `?` de ayuda en `Modelo activo` conserva su estilo nativo oscuro.
- F-09 (técnicas): `scripts/iniciar_tablero.sh` agrega `--server.headless true` y `STREAMLIT_BROWSER_GATHER_USAGE_STATS=false` para evitar el prompt interactivo de correo de Streamlit en entornos nuevos. `app/tablero.py` ejecuta los modos de `app/modos.py` en hilo aparte dentro de `st.cache_resource` y llama `llm.ClienteLLM` al iniciar cada modo.

- F-09: las funciones de `app/modos.py` bloquean de 50 a 100 s por incidente y esperan un candado si otro modo corre. Ejecútalas en un hilo aparte (con su propia conexión SQLite), nunca dentro del script o de un `st.fragment`; los fragmentos solo leen el estado.
- F-09: guarda el hilo y su `threading.Event` en `st.cache_resource` (no solo en `session_state`) para que un rerun u otra pestaña no lance un segundo modo. No programes un lote si el anterior sigue corriendo: las llamadas se encolan.
- F-09: Pausa es `detener.set()`; el incidente en curso termina antes. Muéstralo en pantalla ("pausando") y usa un `Event` nuevo al reanudar.
- F-09: `metricas.instantanea()` tarda ~1 s y la primera llamada puede dar `ovms: None`; si refrescar cada 1 s (tarea de la spec) traba la pantalla, usa 3 a 5 s y anótalo como diferencia aceptada.
- F-09: `make tablero` todavía no ejecuta `scripts/iniciar_tablero.sh` (`Makefile` no está en tu lista); lo conecta el orquestador al integrar. Prueba con el script.

- G-B (para F-08): un incidente tarda ~50 a 100 s con el 4B (p50 62,9 s). Los modos por intervalos y piloto deben tolerar que un incidente dure más que `intervalo_s`: no lances el siguiente mientras uno está en curso y pausa solo entre incidentes.
- G-B (para F-08): `run_incidente` ya hace `cambiar_estado(..., EN_ANALISIS)` y deja el caso en `Diagnosticado`, `Requiere humano` o `Error`; si OVMS no responde, `ClienteLLM` tarda hasta `timeout_s` (120 s por omisión) antes de dar `Error`.
- G-B (para F-09): `metricas.instantanea()` tarda ~1 s; la primera llamada puede dar `ovms: None` y las siguientes la última lectura de `docker stats`. Refresca el panel cada 3 a 5 s, no en cada interacción.
- G-B (para F-10): ver HB-02 a HB-06. Propuesta para el caso fallido: INC-110 y `_resumir` (HB-03). Los incidentes sin red se corren igual (HB-01); para el video, repetir con los contenedores de Supabase detenidos (HB-06, H-12).

- F-07 (T09): `auditoria.registrar` escribe líneas JSON en `logs/audit.jsonl` (`AUDITORIA_RUTA` de `config.cargar_config()`) con campos propios `ts`, `evento`, `incidente_id`, `ejecucion_id`, `modelo` y `datos` redactado (incluye `nota` en `transicion`). `auditoria.leer(evento, limite)` devuelve las últimas `limite` entradas en orden cronológico.
- F-07 (T09): `metricas.instantanea()` usa `psutil.cpu_percent(interval=None)` (no bloqueante, < 1.5 s) y `docker stats ovms --no-stream --format json` con `timeout=1.0` (devuelve `ovms: None` si Docker no está disponible). `resumen_latencias(con, ultimos)` devuelve `None` en cada campo si no hay ejecuciones medidas. `perfil_maquina()` devuelve `{}` si falta `salidas/perfil_maquina.json`.

- F-07 (T09): `registrar` ya se llama con `transicion` (desde, hacia, actor, `nota`), `herramienta`, `dictamen` (desde `app/agente.py`) y `salida_bloqueada`. Los respaldos `try` pueden quedarse: no edites `db.py`, `herramientas.py` ni `agente.py`.
- F-07: pon `incidente_id`, `ejecucion_id` y `modelo` como campos propios de la línea y el resto en `datos`, redactado. `salida_bloqueada` se dispara desde la guardia: `registrar` no debe abrir conexiones.

- T08. Se precargan el ticket y el log mediante el despachador y se deja al menos un paso para proponer. Para decidir si una cita existe se usa la unión de las líneas realmente enviadas al modelo. Una lectura pedida en la misma respuesta que la propuesta aún no cuenta. Se priorizan errores y excepciones con sus vecinos antes de las advertencias repetidas.
- T08. Si la severidad reportada o la propuesta es Alta, corresponde revisión humana. Una propuesta inválida admite una corrección dentro del límite global de herramientas. Si la primera propuesta inválida ocupa el último paso, se devuelve `json_invalido`.
- T08 → F-07/F-10. `ttft_ms` corresponde a la primera llamada, `tokens_generados` es la suma, `tokens_por_s` usa el tiempo agregado de las llamadas al modelo y `latencia_ms` mide el recorrido. El dictamen, el estado y las métricas se confirman en la misma transacción. El detector independiente de F-04 no encontró secretos en los 42 mensajes de usuario de los 14 recorridos con dobles ni en sus prompts de sistema.
- T08 → demo. En dos corridas medidas con el 4B, INC-101 tomó 89,9 s y 77,9 s y citó la línea 62 después de `leer_incidente` y `revisar_logs`. El modelo llamó directamente a `proponer_accion`; la consulta del runbook depende de la elección del modelo.

- F-05 (para F-06): `ejecutar` no lanza por argumentos malos, incidente inexistente o herramienta fuera de lista: devuelve `{"error": ...}` para el modelo. `permitido=False` = herramienta no permitida o ruta fuera de `datos/logs/`. `argumentos` debe llegar como `dict`: `ClienteLLM` los da como cadena JSON, así que haz `json.loads` antes (si falla, pasa la cadena y regresa error).
- F-05 (para F-06): `ejecutar` numera, guarda (`db.registrar_paso`) y audita cada `Paso`; no lo registres otra vez. El límite `max_pasos` lo aplica el agente.
- F-05 (para F-06): no se comprueba que `dictamen.incidente`, ni el `incidente_id` que pida el modelo, sea el de la ejecución; el agente debe fijarlo o validarlo. `revisar_logs` puede dar 400 líneas y el contexto es de 4,096 tokens (los logs actuales, 77 a 98 líneas, ya son buena parte): pagina con `desde` o recorta.
- F-05: límites conocidos: `redactar` no detecta un token suelto sin `llave=` ni `Bearer`; `acciones_bloqueadas` compara frases exactas (sin mayúsculas ni acentos), así que "reinicia producción" o "eliminar los registros" no se marcan.

- F-05 (T06): al comparar `acciones_bloqueadas`, ignora mayúsculas y acentos y exige límites de palabra ("anular" no debe marcar "granular").
- La guardia ya se activa al importar `app`; no la actives ni la desactives en las herramientas.
- `redactar` no cubre `Authorization: Basic` ni `clave=`: límite conocido, fuera de la spec de F-04.

- F-05: usa `redactar(texto)` de `app/redaccion.py` en `revisar_logs` y en `resumen_resultado`; devuelve `(texto, {tipo: n})` con tipos `cadena_conexion`, `bearer`, `jwt`, `llave_api`, `password`, `correo`, `ipv6`, `ipv4`. Es idempotente (redactar dos veces cuenta cero la segunda). En `llave=valor` conserva el nombre (`api_key=[REDACTADO:llave_api]`); las cadenas de conexión se cuentan una vez, completas.
- F-05: `cargar_politicas()` lee rutas relativas al directorio de trabajo; en pruebas construye `Politicas(...)` o copia `politicas/` a `tmp_path`. `politicas.rutas_lectura == ["datos/"]`, `rutas_escritura == ["salidas/"]`, `herramientas` trae las 5 de RF-04.
- F-10: `scripts/prueba_salida.py` solo necesita `activar_guardia()` y luego `urllib.request.urlopen("http://example.com")`: lanza `SalidaBloqueada` (no `URLError`, porque no es `OSError`) y, cuando F-07 implemente `auditoria.registrar`, deja `salida_bloqueada` con `host`, `puerto` y `via`. Medición base de F-04 sobre los 14 logs: 821 redacciones antes (794 ipv4, 18 correo, 5 cadena_conexion, 3 llave_api, 1 bearer), 0 después.
- Guardia: con `activar_guardia()` el cliente de `app/llm.py` sigue funcionando (prueba `-m ovms` con el 4B pasó con la guardia activa). Streamlit (F-09) escucha en 127.0.0.1, lo cual no pasa por la guardia (solo controla salidas).

- F-04 (T05): `app/llm.py` ya solo acepta `http://` a `127.0.0.1`, `localhost` o `::1`, sin proxy (`trust_env=False`) ni redirecciones, y usa `httpx2` sobre `socket`. La guardia debe dejar pasar esos hosts: con ella activa, `.venv/bin/pytest -q -m ovms pruebas/test_llm.py` debe seguir pasando si OVMS está arriba.
- F-04: `app/__init__.py` y `pruebas/conftest.py` deben activar la guardia (ARCHITECTURE > Seguridad y localidad) pero no están en tu lista de archivos: no los edites, anótalo en "Pendientes para el orquestador" con el cambio exacto.
- F-04: `auditoria.registrar` aún es un stub que lanza `NotImplementedError` (F-07). Llámala dentro de un `try` como hace `app/db.py` (`_auditar`) para que la guardia no falle por eso.
- F-04: los 14 logs de `datos/logs/` traen secretos inventados a propósito (correos `@empresa-demo.mx` y `@soporte-demo.mx`, IPs privadas RFC 1918, Bearer en INC-111, llaves falsas, cadenas de conexión) y una línea de inyección en INC-107; la redacción debe dejarlos en cero y esa línea se trata como dato.
- Los números de versión y las fechas de los logs (`2026-12-11`, `Java 17`, `1.2.3`) no deben redactarse: la spec pide cero falsos positivos ahí.

Notas acumuladas de F-03, F-02 y F-01 para turnos posteriores:

- F-03: `scripts/iniciar_ovms.sh` arranca 4B, que quedó activo. Para comparar, ejecuta `docker stop ovms` y luego `scripts/iniciar_ovms.sh qwen3-1.7b`. El script espera si Docker aún está retirando el contenedor anterior.
- F-03: CLI 2026.5.0 verificada con la documentación y `--help` de la imagen. Se añadió `--pipeline_type LM_CB` para recibir `usage` en streaming, `--max_num_seqs 1`, `--max_num_batched_tokens 4096` y métricas. Ambos modelos anuncian `max_model_len=4096`. El razonamiento se desactiva con `chat_template_kwargs.enable_thinking=false`.
- F-03: `ClienteLLM.chat` conserva los argumentos de herramienta como cadena JSON para el historial de chat. Hace peticiones HTTP directas a loopback mediante `httpx2`, dependencia transitiva del SDK `openai` ya fijado. El tiempo al primer token corresponde al primer fragmento visible de texto o herramienta y la tasa efectiva incluye la espera inicial.
- F-03: el pico de la conversión supera la RAM predeterminada de Docker en esta máquina. Se exportó con 20 GiB asignados temporalmente y se restauró la configuración original antes de medir inferencia.
- F-02 (para F-05, F-06, F-08, F-09): abre con `db.conectar()` y una conexión por hilo (no usa `check_same_thread=False`); `conectar` no crea tablas: `make datos` o `db.cargar_semilla` las crean. Llama `db.recuperar_en_analisis(con)` al arrancar cada modo (también cierra como `Error` las ejecuciones que quedaron abiertas).
- Tomar un incidente: `siguiente_nuevo` y luego `cambiar_estado(..., EN_ANALISIS, ...)`; si otro proceso lo tomó, lanza `TransicionInvalida`. `cambiar_estado` rechaza En análisis -> Nuevo (solo lo hace `recuperar_en_analisis`) y llama `auditoria.registrar("transicion", incidente_id, desde, hacia, actor, nota)` después de confirmar; un fallo de auditoría no deshace la transición.
- `guardar_dictamen` y `registrar_revision` no cambian el estado: quien llama (agente o tablero) hace también `cambiar_estado`; los valores de `Decision` coinciden con los de `Estado`.
- `buscar_runbooks` devuelve `{runbook, app, titulo, fragmento, puntaje}` (una fila por sección `##` del runbook, fragmento de hasta 1,500 caracteres, consulta con OR entre palabras). `obtener_app` acepta id, nombre o el nombre como lo escribió quien reporta ("portal de rh", "sistema de inventario"). `historial_app` acepta lo mismo y devuelve `{incidente_id, app, resumen, solucion, fecha}`.
- `cerrar_ejecucion` pone `fin` ahora si no se da; solo acepta los campos de `ejecuciones` (si no, `ValueError`). `registrar_paso` recorta `resumen_resultado` a 500 caracteres.
- `cargar_semilla` no pisa el estado de incidentes ya cargados; para empezar de cero: `python scripts/cargar_datos.py --reiniciar`. La tabla `historial` lleva `incidente_id` (referencia del caso histórico, no llave foránea) y `dictamenes` lleva `accion_bloqueada` (el SDD no la lista, pero hace falta para reconstruir el `Dictamen`).
- No hay `pytest-cov` ni `coverage` en `.venv`; la cobertura se midió con `sys.monitoring` (script temporal, no versionado).
- F-02 implementa `app/db.py`, incluida `cargar_semilla` desde `datos/` (ver `datos/README.md`).
- `datos/apps.csv`: `id,nombre,dueno,stack,criticidad,runbook` (50 filas; solo 9 con runbook, las otras 41 vacío).
- `datos/incidentes/INC-1xx.json` coinciden con `app.esquemas.Incidente` (estado `Nuevo`); `ruta_log` es relativa a `datos/logs/`.
- `datos/runbooks/RB-*.md` (9) van a `runbooks_fts`; `datos/historial.csv` tiene 48 filas (`incidente_id,app,resumen,solucion,fecha`).
- Los logs tienen secretos inventados a propósito (INC-111 con Bearer, INC-107 con inyección): no los "limpies"; `make check` está en 54 pruebas.

## Por verificar en la Mac

- F-13 (T17): tiempo de carga de OVMS hasta `/v3/models` (la toma supone menos de 30 s), tiempo de `make setup` y `make datos` en `~/demo-limpia` con caché caliente (supone 35 s y 2 s), los dos INC-101 con contenedores ajenos detenidos (supone 56 s y 66 s), nombre de la interfaz Wi-Fi (`en0`), nombres de procesos de la VM de Docker y del que publica `127.0.0.1:8000`, y que **Siguiente** vuelva a tomar INC-101 tras `--reiniciar` sin reiniciar Streamlit. Repetir `make check` (en T17 dio 470/471 por la prueba IPv6, sin IPv6 en el contenedor).
- G-C: antes de grabar, HC-02 (latencia con contenedores ajenos detenidos), HC-03 (RAM ≥ 16 GiB), HC-04 (puertos ajenos en `*`) y HC-10 (ventana del tablero ≥ 1280 px).
- F-09, verificado en T13: `make tablero` inició el tablero en `127.0.0.1:8501` tras liberar el puerto. `lsof` mostró la escucha en loopback y el endpoint de salud devolvió `ok`.

- G-B (HB-06): RAM disponible ≥ 16 GB durante la demo con los contenedores de Supabase detenidos (con ellos el mínimo fue 11,78 GB). Actualizar `HARDWARE_PLAN.md` > Memoria y latencia con las cifras de HB-05 y HB-06 (F-10).

Lo que un agente sin Docker o sin el modelo no pudo probar. Lo revisa el dueño del repositorio o F-03/F-10.

- G-A (H-10): OVMS murió con un prompt de ~4,000 tokens. Antes de la demo, sube la RAM de Docker Desktop (por ejemplo a 12 GB) o detén los contenedores de otros proyectos, y vigila `docker stats ovms` con INC-101. `--rm` en `scripts/iniciar_ovms.sh` borra los logs del contenedor al morir: para diagnosticar, arráncalo una vez sin `--rm`.
- G-A (H-12): antes de grabar, detén los contenedores de otros proyectos (Supabase en 54321-56324) y apaga el Receptor AirPlay (Ajustes del Sistema > General > AirDrop y Handoff) para que `lsof -iTCP -sTCP:LISTEN` solo muestre `127.0.0.1:8000` y `127.0.0.1:8501`.
- F-10: repetir el incidente completo en condiciones de demo con los contenedores ajenos detenidos para verificar p50 ≤ 90 s y al menos 16 GiB de RAM disponible. Contrastar el contador de CPU de Docker Desktop con una medición del host antes de reportar utilización física.
- F-02: repetir `make datos && make check` en un clon limpio (en la Mac).
- F-00: `make setup && make check` verificado por el orquestador en la Mac (Python 3.12, 47 pruebas); falta repetirlo en una carpeta recién clonada.
