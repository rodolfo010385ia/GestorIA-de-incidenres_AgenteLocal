# F-11 · Entrega y soberanía

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T15 |
| Agente | Gemini/Neon/medio |
| Alterno | OpenAI/Tierra/medio (si el principal se queda sin capacidad) |
| Dónde corre | Tu Mac |
| Depende de | Compuerta C |
| Skills | `skills/sbom-empaquetado` |
| Rúbrica y requisitos | Sección 5 (SBOM, paquete verificado, SOVEREIGNTY, aprendizajes) y entrega del repo |
| Estado | integrada |

## Objetivo

Dejar el repositorio listo para entregar: README de instalación, SBOM, paquete verificado, SOVEREIGNTY.md y RISKS.md.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `README.md`
- `SOVEREIGNTY.md`
- `RISKS.md`
- `sbom/python.cdx.json`
- `sbom/ovms.cdx.json`
- `scripts/empaquetar.sh`
- env_example (solo si cambia)

## Tareas

- [x] README: qué es, requisitos (macOS, Docker Desktop, Python 3.12), descarga y conversión del modelo, instalación paso a paso desde carpeta limpia, arranque, uso, pruebas, estructura y licencias. Capturas en `docs/capturas/` (sin imágenes aún: pasan al ensayo de F-14).
- [x] SBOM con `cyclonedx-py environment` y `syft openvino/model_server:2026.5.0`.
- [x] `empaquetar.sh`: `git archive` del tag en zip, archivo `.sha256`, y verificación con `shasum -a 256 -c`. El zip no incluye modelos, `.env`, llaves ni logs (el script lo comprueba).
- [x] `SOVEREIGNTY.md`: qué corre en local (8 de 12 componentes), qué datos salen, quién controla cada pieza, qué está bloqueado y qué es ajustable, decisión de liberación con evidencia.
- [x] `RISKS.md`: matriz de riesgos del SDD con el resultado real de la mitigación, 2 aprendizajes y 1 limitación.

## Criterios de aceptación

- [x] Instalar desde el README en una carpeta limpia funciona en menos de 15 minutos con el modelo ya descargado.
- [x] `git ls-files` no muestra nada de `.gitignore`.
- [x] El zip verifica con su SHA-256.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
