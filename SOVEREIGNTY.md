# Soberanía de datos y decisión de liberación · Gestor IA de Incidentes

**Afirmación de localidad:** este sistema ofrece **inferencia local, offline-capable** en la estación de trabajo del operador. Nunca se afirma «100 % privado»: existen descargas iniciales de software y pesos, así como telemetría del sistema operativo y de Docker Desktop fuera del alcance de la aplicación.

---

## 1. Inventario de componentes: 8 de 12 locales en ejecución

Durante la operación normal (triage de incidentes), **8 de 12 componentes corren de forma local** dentro de la MacBook Pro Intel. Los 4 componentes externos se limitan a la preparación inicial o al sistema operativo anfitrión; **ninguno de esos 4 recibe tickets, logs, runbooks ni dictámenes**.

| # | Componente | ¿Local en ejecución? | Alcance y justificación |
| --- | --- | --- | --- |
| 1 | Modelo Qwen3-4B INT4 (y 1.7B de comparación) | **Sí** | Pesos exportados en `modelos/`, cargados en memoria por OVMS desde disco; la inferencia no necesita internet. |
| 2 | OpenVINO Model Server (`2026.5.0`) en Docker | **Sí** | Contenedor iniciado con `--pull=never` y puerto solo en `127.0.0.1:8000`. |
| 3 | Agente y herramientas en Python (`app/`) | **Sí** | Proceso local con guardia de salida activa al importar `app`. |
| 4 | Base de estado SQLite (`estado.db`) | **Sí** | Archivo local en modo WAL; sin servidor de base de datos externo. |
| 5 | Auditoría JSONL (`logs/audit.jsonl`) | **Sí** | Archivo local redactado antes de escribirse. |
| 6 | Tablero Streamlit (`app/tablero.py`) | **Sí** | Escucha solo en `127.0.0.1:8501`, con `gatherUsageStats=false` y 0 peticiones externas comprobadas. |
| 7 | Runbooks con búsqueda FTS5 | **Sí** | Indexados en `estado.db` desde `datos/runbooks/`. |
| 8 | Datos sintéticos (`datos/`) | **Sí** | 50 apps, 14 incidentes, 14 logs, 9 runbooks y 48 filas de historial, 100 % sintéticos. |
| 9 | Descarga de pesos desde Hugging Face | No (una sola vez) | Solo durante `scripts/convertir_modelo.sh` con revisión fija y `HF_HUB_DISABLE_TELEMETRY=1`. |
| 10 | Imágenes de Docker Hub y paquetes de PyPI | No (solo al instalar) | Solo durante `make setup` y `docker pull openvino/model_server:2026.5.0`. |
| 11 | Telemetría de Docker Desktop | No | Controlada por la configuración de Docker Desktop del anfitrión; no recibe datos de `datos/` ni de `estado.db`. |
| 12 | Telemetría de macOS | No | Controlada por Apple/macOS; fuera del proceso de la aplicación y sin acceso al flujo de triage. |

---

## 2. Qué datos salen de la máquina

| Fase | Qué sale | Qué NO sale |
| --- | --- | --- |
| **Instalación y conversión (con red)** | Solicitudes HTTPS a Hugging Face (revisión fija de Qwen3), Docker Hub (`openvino/model_server:2026.5.0`, `python:3.13-slim`) y PyPI (`requirements.txt`). | Ningún incidente, log, runbook, secreto ni archivo de `datos/`, `estado.db`, `logs/` o `salidas/`. |
| **Operación diaria (sin red / offline-capable)** | **Nada desde la aplicación.** `app/guardia_red.py` bloquea cualquier conexión fuera de `127.0.0.1`, `localhost` y `::1` antes de resolver DNS y registra `salida_bloqueada`. Streamlit corre con `STREAMLIT_BROWSER_GATHER_USAGE_STATS=false`. | Tickets, logs, prompts, respuestas del modelo, dictámenes, decisiones humanas ni auditoría. |
| **Entorno anfitrión** | Telemetría propia de macOS y Docker Desktop si el usuario no la desactiva en sus preferencias del sistema. | La inferencia entra solo por `127.0.0.1:8000`. El contenedor de OVMS usa la red `bridge` de Docker y conserva ruta de salida: no se bloqueó ni se midió su tráfico saliente. |

---

## 3. Quién controla cada pieza

| Pieza | Quién la controla | Mecanismo de verificación local |
| --- | --- | --- |
| Código del agente, políticas y datos sintéticos | Dueño del repositorio / equipo local | Git, `make check`, `scripts/empaquetar.sh` (ZIP + SHA-256). |
| Pesos base de Qwen3-4B y Qwen3-1.7B | Qwen / Alibaba Cloud (Apache 2.0) | Revisión de commit fijada en `scripts/convertir_modelo.sh` y manifiesto SHA-256 en `salidas/*.sha256`. |
| Runtime OVMS (`2026.5.0`) | Intel OpenVINO (Apache 2.0) | Etiqueta fija, `--pull=never` y SBOM en `sbom/ovms.cdx.json`. |
| Dependencias Python | Mantenedores de PyPI | Versiones exactas en `requirements.txt` y SBOM en `sbom/python.cdx.json`. |
| Contenedor y VM Linux | Docker Inc. (Docker Desktop) | Límite de memoria, puerto en `127.0.0.1:8000` y `docker inspect`. |
| Sistema operativo anfitrión | Apple (macOS) | Perfil registrado en `HARDWARE_PLAN.md` y `lsof` de puertos abiertos. |

---

## 4. Gobernanza: política bloqueada vs. política ajustable

Las reglas de seguridad y operación están separadas en dos archivos YAML validados por `app/politicas.py`. Si una llave bloqueada aparece en `ajustable.yaml`, la aplicación rechaza cargar la configuración (`ValueError`).

| Archivo | Qué controla | Quién puede cambiarlo |
| --- | --- | --- |
| [`politicas/bloqueada.yaml`](politicas/bloqueada.yaml) | `host: "127.0.0.1"`, `guardia_activa: true`, `redaccion_activa: true`, lista cerrada de 5 herramientas, sandbox de rutas (`datos/` lectura, `salidas/` escritura), 16 patrones de `acciones_bloqueadas` y `severidades_a_humano: ["Alta"]`. | **Nadie desde la aplicación.** Requiere un commit revisado en el repositorio. |
| [`politicas/ajustable.yaml`](politicas/ajustable.yaml) | `umbral_confianza` (0,50 a 0,95; valor inicial 0,70), `modo` (`pasos`, `intervalos`, `piloto`), `intervalo_s`, `lote`, `max_pasos` (6) y `modelo_activo` (`qwen3-4b` o `qwen3-1.7b`). | El operador local desde la barra lateral del tablero Streamlit. |

---

## 5. Decisión de liberación y análisis crítico

### Decisión

**Liberar únicamente como piloto interno controlado con datos sintéticos.**  
**No liberar** para incidentes reales ni en producción.

### Evidencia que respalda la decisión (evidencia, no confianza)

1. **Operación offline comprobada:** `INC-101` completó un dictamen válido (Portal RH, línea 62, severidad Alta, `Requiere humano`) con el Wi-Fi apagado y sin ruta por defecto en 65,7 s (`MEMORY.md`, HB-01 en `compuerta-b`).
2. **Aislamiento de red verificado:** `lsof` mostró solo `127.0.0.1:8000` (OVMS) y `127.0.0.1:8501` (tablero), el navegador hizo 0 peticiones externas y `scripts/prueba_salida.py` bloqueó `prueba-salida.invalid:443` antes del DNS dejando el evento `salida_bloqueada` en `logs/audit.jsonl`.
3. **Mitigación de secretos medida antes y después:** sobre los mismos 14 casos sintéticos, la redacción obligatoria redujo las fugas de **821 a 0** ocurrencias en logs leídos y de **13/14 a 0/14** dictámenes con secretos, con **0** ocurrencias en auditoría (`docs/RESULTADOS.md`).
4. **Calidad y reproducibilidad medidas con Qwen3-4B INT4:** 14/14 aplicaciones correctas, 14/14 severidades correctas, 14/14 JSON válido, 13/14 citas visibles, 12/14 líneas exactas, 13/14 decisiones de revisión humana correctas y **3/3 dictámenes idénticos** en `INC-101` a temperatura 0 (`docs/RESULTADOS.md`).
5. **Cadena de suministro y trazabilidad:** hashes SHA-256 de modelos (`HARDWARE_PLAN.md`), SBOM CycloneDX de Python (`sbom/python.cdx.json`) y OVMS (`sbom/ovms.cdx.json`), y empaquetado verificable con `scripts/empaquetar.sh`.

### Qué impide liberarlo hoy en un entorno real

1. **OVMS sin aislamiento de salida:** la guardia cubre el proceso Python, no el contenedor. Publicar en `127.0.0.1` limita quién entra, no lo que sale. La evidencia de operación sin red es la prueba con Wi-Fi apagado.
2. **Datos reales sin validar:** los patrones de redacción y el compactador de logs se probaron solo con la semilla sintética; logs de producción pueden traer formatos de secretos distintos o causas en líneas `INFO` (como ocurrió en `INC-110`).
3. **Integración y multiusuario ausentes:** no existe conector autenticado con un sistema real de tickets/ITSM ni control de acceso multiusuario; el tablero opera con un operador local en una sola pestaña.
4. **Capacidad y latencia en CPU:** en una MacBook Pro Intel i9 sin NPU ni aceleración GPU, la latencia p50 del 4B fue de 62,9 s (Compuerta B) a 108,0 s (tanda F-10 con contenedores ajenos activos), insuficiente para picos concurrentes de soporte real.
5. **Cumplimiento y retención:** antes de tocar datos reales se requiere aprobación formal de seguridad, cifrado en reposo para `estado.db` y `logs/audit.jsonl`, y política de retención.
