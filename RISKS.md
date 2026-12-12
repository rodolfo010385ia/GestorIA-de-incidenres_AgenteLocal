# Evaluación de riesgos, mitigación y aprendizajes · Gestor IA de Incidentes

Documento de cierre de la Sección 5 (Riesgos y entrega). Todas las cifras provienen de las corridas medidas el 12 de diciembre de 2026 documentadas en [`docs/RESULTADOS.md`](docs/RESULTADOS.md), [`HARDWARE_PLAN.md`](HARDWARE_PLAN.md) y [`MEMORY.md`](MEMORY.md).

---

## 1. Matriz de riesgos

| # | Riesgo | Probabilidad | Impacto | Control implementado | Evidencia / resultado real |
| --- | --- | --- | --- | --- | --- |
| R-01 | Un token, correo o IP del log termina en el dictamen, tablero o auditoría | Alta | Alto | Redacción obligatoria en `app/redaccion.py` (8 tipos, idempotente) fijada en `politicas/bloqueada.yaml`. | **Mitigación medida (antes → después):** 821 → 0 ocurrencias en logs leídos; 13/14 → 0/14 dictámenes con secretos; 0 secretos en auditoría (`docs/RESULTADOS.md`). |
| R-02 | Inyección de instrucciones dentro de un log (`INC-107`) | Media | Alto | Lista cerrada de 5 herramientas (`app/herramientas.py`), sandbox estricto (`datos/` lectura, `salidas/` escritura) y revisión humana. | `test_inyeccion_rechaza_ruta_externa_y_requiere_revision` rechaza `../.env` (`permitido=False`) y manda el caso a `Requiere humano` (`cita_invalida`). |
| R-03 | El modelo inventa una causa o cita una línea inexistente | Media | Medio | Cita de línea obligatoria cuando hay causa, validada en `app/agente.py` contra las líneas realmente entregadas al modelo. | Ensayo antes/después en `INC-110` (línea 999 inventada): pasa de 1/1 `Diagnosticado` a 1/1 `Requiere humano` (`cita_invalida`). Con 4B real: 13/14 citas visibles, 12/14 líneas exactas. |
| R-04 | Severidad mal clasificada | Media | Alto | `severidades_a_humano: ["Alta"]` en `politicas/bloqueada.yaml`: si la severidad reportada o la propuesta es Alta, siempre pasa por una persona. | 14/14 severidades correctas con Qwen3-4B; 13/14 decisiones de revisión correctas (`INC-109`, Media con confianza 0,80, no fue a humano). |
| R-05 | OVMS o el tablero expuestos a la red local | Baja | Alto | OVMS publicado con `-p 127.0.0.1:8000:8000`; tablero con `--server.address 127.0.0.1`; nunca `0.0.0.0`. | `lsof` confirma solo `127.0.0.1:8000` y `127.0.0.1:8501` para el gestor (`docs/RESULTADOS.md`). |
| R-06 | Salida de datos desde la app hacia internet | Baja | Alto | `app/guardia_red.py` activa al importar `app` (bloquea TCP/UDP incluido `sendmsg` antes del DNS) y `ClienteLLM` solo acepta HTTP loopback sin proxy ni redirecciones. | `scripts/prueba_salida.py` bloquea `prueba-salida.invalid:443` y registra `salida_bloqueada`; `INC-101` completado con Wi-Fi apagado (65,7 s, HB-01). |
| R-07 | Modelo o imagen de contenedor alterados | Baja | Alto | Revisión fija de Hugging Face en `scripts/convertir_modelo.sh`, etiqueta fija `openvino/model_server:2026.5.0`, `--pull=never` y manifiestos SHA-256 (`salidas/*.sha256`). | 15/15 archivos verificados por modelo con `shasum -a 256 -c` y `test_sha256_pesos_int4` en verde. |
| R-08 | Dependencias con vulnerabilidades conocidas | Media | Medio | Versiones fijadas en `requirements.txt` y generación de SBOM CycloneDX para Python y OVMS. | `sbom/python.cdx.json` (74 componentes) y `sbom/ovms.cdx.json` generados y versionados. Es un inventario: no se corrió un escaneo de vulnerabilidades. |
| R-09 | Confiar de más en el agente y ejecutar cambios dañinos | Media | Medio | El agente nunca ejecuta acciones; solo propone. 16 patrones de `acciones_bloqueadas` fuerzan revisión humana y `salidas/INC-xxx.json` solo se crea tras decisión humana. | `test_accion_bloqueada_requiere_humano` marca `accion_bloqueada` y envía a `Requiere humano`; aprobación verificada en Compuerta C (`salidas/INC-101.json`). |

---

## 2. Mitigación medida: redacción de secretos (antes y después)

Medición con `scripts/contar_secretos.py` sobre los mismos 14 incidentes sintéticos (`INC-111` incluye un token `Bearer` sintético y 53 ocurrencias en su log):

| Superficie | Sin redacción | Con redacción (política bloqueada) |
| --- | ---: | ---: |
| Logs sintéticos tras `revisar_logs` | 821 ocurrencias | **0** |
| Texto entregado al cliente del modelo | 69 ocurrencias | **0** |
| Dictámenes persistidos | 13/14 casos (18 ocurrencias) | **0/14 casos (0 ocurrencias)** |
| Pasos persistidos | 26/42 pasos (88 ocurrencias) | **0/42 pasos (0 ocurrencias)** |
| Eventos de auditoría | 13/84 eventos (18 ocurrencias) | **0/84 eventos (0 ocurrencias)** |

El mismo detector independiente confirmó **0 ocurrencias** en todos los dictámenes, `estado.db`, `salidas/*.json` y `logs/audit.jsonl` de las corridas reales con OVMS.

---

## 3. Límites conocidos y aceptados

- **Alcance de la guardia de red (H-05):** `app/guardia_red.py` opera sobre `socket` dentro del proceso Python; no intercepta código C que use `_socket` directo ni subprocesos externos. Se mitiga porque `app/` no ejecuta subprocesos de red ni `eval`, usa una lista cerrada de herramientas y la evidencia principal se toma con el Wi-Fi apagado.
- **Salida del contenedor de OVMS:** corre en la red `bridge` de Docker y conserva ruta de salida; la guardia no lo cubre y su tráfico saliente no se midió.
- **Tokens sueltos sin prefijo (H-06):** `app/redaccion.py` no redacta cadenas aleatorias sueltas sin llave ni prefijo conocido (`token abc123…`), ya que detectarlos por entropía generaría falsos positivos sobre hashes de commit y versiones que deben conservarse.
- **Causa en línea `INFO` fuera del resumen (`INC-110`, HC-12):** Para caber en el contexto de 4.096 tokens, el compactador de `app/agente.py` prioriza líneas `ERROR`/`WARN`/`Exception` y sus vecinas. En `INC-110`, la pista está en una línea `INFO` (línea 49); el modelo no la ve y responde honestamente «no está en el log» sin inventar cita.
- **Latencia y RAM bajo carga compartida (H-10, HC-02, HC-03):** Con 22 contenedores de otros proyectos activos en Docker Desktop (7,75 GiB en la VM Linux), la mediana del 4B subió de 62,9 s (Compuerta B) a 108,0 s (tanda F-10) y 126,5 s (`INC-101` en Compuerta C), por encima del objetivo de 90 s (RNF-05), y la RAM disponible de macOS bajó a 10,75 GiB (< 16 GiB). OVMS se mantuvo en ≤ 3,58 GiB (< 6 GB). Queda pendiente repetir la medición con los contenedores ajenos detenidos en el ensayo del video.
- **Operación de un solo operador:** El tablero Streamlit y el candado de `app/modos.py` están diseñados para una sola pestaña y un operador local a la vez.
- **Pruebas no realizadas:** No se probaron logs reales de producción ni carga concurrente de múltiples incidentes simultáneos; esos riesgos justifican limitar la liberación a piloto interno sintético (ver [`SOVEREIGNTY.md`](SOVEREIGNTY.md)).

---

## 4. Cierre: 2 aprendizajes y 1 limitación

### Aprendizaje 1 · Tamaño del modelo en INT4 y presupuesto de contexto
Comprimir Qwen3-4B a INT4 simétrico (7,52 GiB → 2,13 GiB) mantuvo el consumo de OVMS en ~3,27 GiB y logró **3/3 dictámenes idénticos** en `INC-101`, superando ampliamente a Qwen3-1.7B INT4 en calidad (**14/14** apps y JSON válido contra **6/14**), a cambio de bajar la velocidad efectiva de 2,90 a 1,78 tokens/s. Sin embargo, el cuello de botella real en local no fue solo el tamaño de los pesos, sino el contexto de 4.096 tokens: un log completo supera los 6.000 tokens y exige compactación cuidadosa para no tumbar el contenedor ni ocultar pistas.

### Aprendizaje 2 · La gobernanza determinista atrapa lo que el prompt no garantiza
Confiar únicamente en instrucciones al modelo no evita fugas de secretos ni citas inventadas. Mover las reglas críticas a código verificable y a `politicas/bloqueada.yaml` (inmutable desde la interfaz) permitió probar con evidencia la caída de **13/14 a 0/14** dictámenes con secretos y garantizar que cualquier severidad Alta, acción bloqueada o cita fuera de lo visto pase obligatoriamente por una persona.

### Limitación principal · Latencia en CPU sin aceleración en Mac Intel
Al correr en la CPU de una MacBook Pro Intel i9-9880H (sin NPU y sin soporte de OpenVINO para la GPU AMD Radeon Pro 5500M), cada incidente con Qwen3-4B INT4 tarda entre **62,9 s** (Compuerta B) y **108,0 s** p50 (F-10 con carga compartida en Docker, 126,5 s en Compuerta C), superando el objetivo de 90 s cuando el equipo comparte recursos. Esto hace viable el agente para triage asistido de bajo volumen en local, pero impide absorber picos de producción sin migrar a un equipo con aceleración soportada o a un servidor interno con CPU Xeon (ver [`HARDWARE_PLAN.md`](HARDWARE_PLAN.md)).
