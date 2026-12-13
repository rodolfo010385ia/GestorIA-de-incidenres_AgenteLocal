# Gestor IA de Incidentes

Agente de IA con **inferencia local, offline-capable** para el triage de incidentes de soporte de ~50 aplicaciones web. Lee el incidente y su log, redacta secretos antes de enviarlos al modelo, confirma la aplicación afectada, cita la línea exacta del log que explica la causa, propone pasos de diagnóstico y deja cada caso listo para que una persona lo apruebe, corrija o rechace.

- **Modelo:** Qwen3-4B en INT4 simétrico (`group_size=128`), servido por OpenVINO Model Server (OVMS `2026.5.0`) en Docker, en CPU, en `127.0.0.1:8000` (con Qwen3-1.7B INT4 para comparación).
- **Estado y tablero:** SQLite en modo WAL con FTS5 (`estado.db`), auditoría JSONL redactada (`logs/audit.jsonl`) y tablero Streamlit en `127.0.0.1:8501`.
- **Datos:** 100 % sintéticos. Proyecto de la Unidad 5 (Agentic AI) del programa Intel AI for Future Workforce.

> **Estado:** versión lista para entrega de piloto interno con datos sintéticos. Ver decisión y evidencia en [`SOVEREIGNTY.md`](SOVEREIGNTY.md), [`RISKS.md`](RISKS.md) y [`docs/RESULTADOS.md`](docs/RESULTADOS.md).

---

## Requisitos

| Componente | Requisito |
| --- | --- |
| Sistema operativo | macOS (probado en MacBook Pro Intel x86-64, macOS 26.7.3); Linux x86-64 sin probar |
| Python | Python 3.12 (`python3.12` en el `PATH`) |
| Contenedores | Docker Desktop (al menos 8 GB de RAM asignados para inferencia; 20 GB temporales si conviertes el modelo desde cero) |
| Espacio en disco | ~10 GB libres para descargar y convertir los pesos a OpenVINO INT4 |
| Red | Solo necesaria durante la instalación inicial y la descarga/conversión del modelo; la operación normal funciona sin internet |

---

## Instalación paso a paso (carpeta limpia)

Con el modelo ya descargado y convertido, la instalación desde cero toma **menos de 5 minutos** (`make setup` tomó ~35 s en la verificación de Compuerta C).

### 1. Obtener el código

**Opción A · Desde GitHub:**

```bash
git clone https://github.com/rodolfo010385ia/GestorIA-de-incidenres_AgenteLocal.git gestor-ia-incidentes
cd gestor-ia-incidentes
```

**Opción B · Desde el paquete verificado (`.zip` + `.sha256`):**

```bash
shasum -a 256 -c gestor-ia-incidentes-<tag>.zip.sha256
unzip gestor-ia-incidentes-<tag>.zip
cd gestor-ia-incidentes
```

### 2. Configurar variables locales (opcional)

Los valores predeterminados ya apuntan a `127.0.0.1`. Si necesitas ajustarlos, copia la plantilla (nunca subas `.env`):

```bash
cp env_example .env
```

### 3. Crear el entorno virtual e instalar dependencias

```bash
make setup
```

Crea `.venv` con Python 3.12 e instala las versiones fijadas en `requirements.txt`.

### 4. Cargar la base SQLite con datos sintéticos

```bash
make datos
```

Crea `estado.db` (modo WAL + FTS5) y carga 50 aplicaciones, 14 incidentes en estado `Nuevo`, 48 filas de historial y 9 runbooks. Para reiniciar la base a su estado inicial:

```bash
.venv/bin/python scripts/cargar_datos.py --reiniciar
```

### 5. Descargar OVMS y convertir el modelo (una sola vez, requiere red)

Si ya tienes `modelos/qwen3-4b-int4-ov` (y opcionalmente `modelos/qwen3-1.7b-int4-ov`) convertidos, cópialos o enlázalos en `modelos/` y salta al paso 6.

```bash
# 1. Imagen fija de OpenVINO Model Server
docker pull openvino/model_server:2026.5.0

# 2. Conversión a INT4 simétrico (asignar ~20 GB temporales a Docker Desktop)
mkdir -p salidas
scripts/convertir_modelo.sh Qwen/Qwen3-4B modelos/qwen3-4b-int4-ov
scripts/hash_modelo.sh modelos/qwen3-4b-int4-ov > salidas/qwen3-4b.sha256

# (Opcional) Modelo de comparación
scripts/convertir_modelo.sh Qwen/Qwen3-1.7B modelos/qwen3-1.7b-int4-ov
scripts/hash_modelo.sh modelos/qwen3-1.7b-int4-ov > salidas/qwen3-1.7b.sha256
```

Compara el SHA-256 de los pesos con la tabla de [`HARDWARE_PLAN.md`](HARDWARE_PLAN.md):

```bash
shasum -a 256 modelos/qwen3-4b-int4-ov/openvino_model.bin
```

---

## Arranque y uso

### 1. Levantar OVMS en `127.0.0.1:8000`

```bash
make ovms
```

Arranca el contenedor `ovms` con `--pull=never`, solo en `127.0.0.1:8000`, en CPU y con `qwen3-4b`. Para cambiar al modelo de comparación:

```bash
docker stop ovms
make ovms MODELO=qwen3-1.7b
```

### 2. Abrir el tablero en `127.0.0.1:8501`

En otra terminal:

```bash
make tablero
```

Abre `http://127.0.0.1:8501` en el navegador (con telemetría de Streamlit desactivada y sin peticiones externas).

### 3. Operación del tablero

- **Panel izquierdo («Ahora mismo»):** muestra el modelo activo, precisión `INT4`, dispositivo `CPU` (GPU y NPU sin uso), CPU/RAM de la Mac y del contenedor OVMS, y controles de [`politicas/ajustable.yaml`](politicas/ajustable.yaml).
- **Modos de ejecución:**
  - **Por pasos:** presiona **Siguiente** para analizar un incidente `Nuevo` (por ejemplo, `INC-101`).
  - **Por intervalos:** analiza un lote configurable cada `N` segundos.
  - **Piloto:** procesa la cola en serie hasta vaciarla o hasta pulsar **Pausar** (termina el incidente en curso antes de detenerse).
- **Bandeja humana:** cualquier incidente con severidad `Alta`, confianza menor al umbral (0,70), acción bloqueada, JSON inválido o cita de línea inválida pasa a `Requiere humano`. El operador decide **Aprobar**, **Corregir** o **Rechazar**; al aprobar o corregir se escribe el dictamen final en `salidas/INC-xxx.json`.
- **Ver log:** muestra el log redactado y los pasos de herramientas ejecutados con sus tiempos.

La interfaz de referencia interactiva está en [`docs/maqueta/index.html`](docs/maqueta/index.html). Las capturas de pantalla están en [Capturas de evidencia](#capturas-de-evidencia).

---

## Capturas de evidencia

Las capturas que acompañan la rúbrica están en [`docs/capturas/`](docs/capturas/). Son cuadros recortados de las grabaciones del video (12 de diciembre de 2026).

| Sección de la rúbrica | Qué muestra | Captura |
| --- | --- | --- |
| 1 · Problema | Situación, brecha, impacto y necesidad | [`01-problema.png`](docs/capturas/01-problema.png) |
| 1 · Problema | Perfil de la Mac | [`02-perfil-mac.png`](docs/capturas/02-perfil-mac.png) |
| 2 · Diseño | Diagrama con el recorrido de una solicitud | [`03-diagrama.png`](docs/capturas/03-diagrama.png) |
| 2 · Diseño | Model card de Qwen3-4B | [`04-model-card.png`](docs/capturas/04-model-card.png) |
| 2 · Diseño | Memoria y latencia | [`06-hardware-plan.png`](docs/capturas/06-hardware-plan.png) |
| 3 · Demo | Paquete verificado | [`07-shasum-ok.png`](docs/capturas/07-shasum-ok.png) |
| 3 · Demo | Dispositivo declarado en el tablero | [`08-panel-maquina.png`](docs/capturas/08-panel-maquina.png) |
| 3 · Demo | Tarea principal INC-101 | [`09-inc-101.png`](docs/capturas/09-inc-101.png) |
| 3 · Demo | Uso de CPU durante la inferencia | [`09-monitor.png`](docs/capturas/09-monitor.png) |
| 3 · Demo | Aprobación humana y archivo final | [`10-aprobado.png`](docs/capturas/10-aprobado.png) |
| 4 · Evidencia | Wi-Fi apagado y `ping` fallido | [`11-sin-red.png`](docs/capturas/11-sin-red.png) |
| 4 · Evidencia | Puertos en escucha (columna de usuario tapada) | [`12-lsof.png`](docs/capturas/12-lsof.png) |
| 4 · Evidencia | Salida bloqueada y log de auditoría | [`12-auditoria.png`](docs/capturas/12-auditoria.png) |
| 4 · Evidencia | Misma tarea sin red | [`13-dictamen-sin-red.png`](docs/capturas/13-dictamen-sin-red.png) |
| 5 · Riesgos | Matriz de riesgos | [`14-matriz.png`](docs/capturas/14-matriz.png) |
| 5 · Riesgos | Mitigación de secretos, antes y después | [`14-antes-despues.png`](docs/capturas/14-antes-despues.png) |
| 5 · Riesgos | Política bloqueada y ajustable | [`15-politicas.png`](docs/capturas/15-politicas.png) |
| 5 · Riesgos | Decisión de liberación | [`16-soberania.png`](docs/capturas/16-soberania.png) |

En `12-lsof.png` el gestor escucha solo en `127.0.0.1:8000` y `127.0.0.1:8501`; los demás puertos son de otros programas de la Mac.

---

## Pruebas, evidencia y benchmark

```bash
# Linter, formato y suite de pruebas automatizadas (sin necesidad de OVMS ni internet)
make check

# Medición de mitigación de secretos (antes y después sobre los 14 casos)
.venv/bin/python scripts/contar_secretos.py

# Prueba de guardia de salida (bloquea conexión externa y registra salida_bloqueada)
.venv/bin/python scripts/prueba_salida.py

# Perfil de hardware de la Mac (guarda salidas/perfil_maquina.json)
scripts/perfil_maquina.sh

# Benchmark completo contra OVMS activo (guarda resultados en bench/resultados/)
make bench MODELO=qwen3-4b

# Pruebas en vivo contra OVMS y verificación de puertos/hashes
.venv/bin/pytest -q -m ovms pruebas/test_casos.py
```

Para comprobar exposición de puertos en macOS:

```bash
lsof -nP -iTCP:8000 -iTCP:8501 -sTCP:LISTEN
```

Solo deben aparecer `127.0.0.1:8000` y `127.0.0.1:8501`.

---

## SBOM y empaquetado verificable

### SBOM (CycloneDX JSON)

Los manifiestos de dependencias se encuentran en `sbom/`:

- [`sbom/python.cdx.json`](sbom/python.cdx.json): generado con `cyclonedx-py` **9.0.2** (`cyclonedx-bom==9.0.2`).
- [`sbom/ovms.cdx.json`](sbom/ovms.cdx.json): generado con `syft` **1.57.2** sobre `openvino/model_server:2026.5.0`.

Para regenerarlos:

```bash
source .venv/bin/activate
cyclonedx-py environment -o sbom/python.cdx.json
syft openvino/model_server:2026.5.0 -o cyclonedx-json=sbom/ovms.cdx.json
```

### Paquete ZIP con verificación SHA-256

```bash
scripts/empaquetar.sh HEAD   # o un tag de release como v1.0.0
```

El script crea `dist/gestor-ia-incidentes-<tag>.zip` y `dist/gestor-ia-incidentes-<tag>.zip.sha256` con `git archive`, comprueba con `unzip -l` que no entren `modelos/`, `.env`, `estado.db`, `logs/`, `salidas/`, `dist/`, `.venv/` ni llaves (`*.key`, `*.pem`), y verifica la suma con `shasum -a 256 -c`.

---

## Estructura del repositorio

```text
README.md  env_example  requirements.txt  pyproject.toml  Makefile  .gitignore
HARDWARE_PLAN.md  SOVEREIGNTY.md  RISKS.md
politicas/    bloqueada.yaml  ajustable.yaml
datos/        apps.csv  incidentes/  logs/  runbooks/  historial.csv  esperados.csv
app/          agente.py  auditoria.py  config.py  db.py  esquema.sql  esquemas.py
              estilo.css  guardia_red.py  herramientas.py  llm.py  metricas.py
              modos.py  politicas.py  redaccion.py  tablero.py  prompts/sistema.md
scripts/      cargar_datos.py  perfil_maquina.sh  convertir_modelo.sh  hash_modelo.sh
              iniciar_ovms.sh  iniciar_tablero.sh  bench.py  prueba_salida.py
              contar_secretos.py  empaquetar.sh
pruebas/      conftest.py  dobles.py  test_*.py
sbom/         python.cdx.json  ovms.cdx.json
docs/         SDD.md  ARCHITECTURE.md  PLAN.md  RESULTADOS.md  maqueta/
(fuera de git: modelos/  estado.db  logs/  salidas/  .env  dist/  bench/resultados/)
```

### Documentos clave

| Documento | Contenido |
| --- | --- |
| [`HARDWARE_PLAN.md`](HARDWARE_PLAN.md) | Perfil de la Mac, conversión INT4, SHA-256 de modelos, memoria, latencia y alternativa Xeon |
| [`SOVEREIGNTY.md`](SOVEREIGNTY.md) | Inventario 8/12 local, flujos de datos, control, políticas y decisión de liberación |
| [`RISKS.md`](RISKS.md) | Matriz de riesgos, mitigación medida (821 → 0), límites aceptados, 2 aprendizajes y 1 limitación |
| [`docs/RESULTADOS.md`](docs/RESULTADOS.md) | Tabla de pruebas de 4 categorías, benchmark 1.7B vs 4B, reproducibilidad y caso fallido |
| [`docs/SDD.md`](docs/SDD.md) | Especificación completa de diseño y trazabilidad con la rúbrica |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Arquitectura, contratos entre módulos y presupuesto de contexto |

---

## Licencias

- **Código de este repositorio:** uso académico/demostrativo dentro del proyecto Unidad 5 (Intel AI for Future Workforce).
- **Modelos Qwen3-4B y Qwen3-1.7B:** Apache License 2.0 ([Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B), [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B)).
- **OpenVINO Model Server (`2026.5.0`) y Optimum Intel:** Apache License 2.0.
- **Dependencias de Python y contenedor:** ver licencias individuales en [`sbom/python.cdx.json`](sbom/python.cdx.json) y [`sbom/ovms.cdx.json`](sbom/ovms.cdx.json).

---

## Lo que no se sube al repositorio

`modelos/`, `.env`, `estado.db`, `estado.db-*`, `/logs/`, `salidas/`, `dist/`, `bench/resultados/`, `.venv/`, `*.key` y `*.pem` (ver [`.gitignore`](.gitignore)).
