# F-07 · Auditoría y métricas

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T09 |
| Agente | Gemini/Hidrogen/medio |
| Alterno | OpenAI/Sol/medio (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | F-06 |
| Skills | `skills/evidencia-rubrica` |
| Rúbrica y requisitos | Sección 3 (dispositivo y latencia) y 4 (log JSON); RF-12, RF-13, RNF-08 |
| Estado | en revisión |

## Objetivo

Implementar el log de auditoría en JSON y las métricas de máquina y latencia que alimentan el panel izquierdo y los KPIs.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/auditoria.py`
- `app/metricas.py`
- `pruebas/test_auditoria.py`
- `pruebas/test_metricas.py`

## Tareas

- [x] `registrar` con `logging` y un formateador JSON hacia `logs/audit.jsonl`; campos del ejemplo del SDD; pasa `datos` por `redactar`; crea `logs/` si no existe.
- [x] `leer` con filtro por evento.
- [x] `instantanea` con psutil y `docker stats ovms --no-stream --format json` (tolerante si Docker no está); GPU "no usada" y NPU "no disponible".
- [x] `resumen_latencias` desde `ejecuciones` (p50, p95, ttft p50, tokens por segundo).
- [x] `perfil_maquina` lee `salidas/perfil_maquina.json` de F-03.
- [x] Conectar `db.cambiar_estado` y `herramientas.ejecutar` a `registrar` si aún usan el `try` de respaldo (ya conectados; los `try` se conservan sin editar `db.py` ni `herramientas.py`, según `MEMORY.md`).

## Criterios de aceptación

- [x] Una corrida de INC-101 deja líneas `transicion`, `herramienta` y `dictamen` en `logs/audit.jsonl`, sin secretos.
- [x] `instantanea()` responde en menos de 1.5 s.
- [x] Las pruebas no requieren Docker (usan un doble del comando).
- [ ] `make check` en verde (439 pasan y 12/12 nuevas en verde; 2 pruebas previas en `pruebas/test_db.py` y `pruebas/test_herramientas.py` asumían `auditoria.registrar` como stub y quedaron anotadas para Compuerta B).
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
