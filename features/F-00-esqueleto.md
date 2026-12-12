# F-00 · Esqueleto y entorno

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T01 |
| Agente | OpenAI/Tierra/medio |
| Alterno | Gemini/Carbon/medio (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | ninguna |
| Skills | `skills/orquestador-turno` |
| Rúbrica y requisitos | Base para las 5 secciones; RNF-11, RNF-12 |
| Estado | integrada |

## Objetivo

Dejar el repositorio listo para que cada feature solo llene su módulo: entorno, herramientas de calidad, stubs que respetan los contratos y pruebas que corren desde el primer día.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `requirements.txt`
- `pyproject.toml`
- `Makefile`
- `app/__init__.py`
- `app/config.py`
- `app/esquemas.py`
- app/*.py (solo stubs de los demás módulos)
- `pruebas/conftest.py`
- `pruebas/dobles.py`
- `pruebas/test_esquemas.py`
- `pruebas/test_contratos.py`
- `datos/.gitkeep, salidas/.gitkeep, politicas/.gitkeep, sbom/.gitkeep, scripts/.gitkeep`

## Tareas

- [x] `requirements.txt` con versiones fijadas: pydantic 2, openai, streamlit, psutil, pyyaml, pytest, ruff, cyclonedx-bom. Nada más.
- [x] `pyproject.toml` con la configuración de ruff (líneas de 100, reglas E, F, I, UP, B) y de pytest (`testpaths = ["pruebas"]`, marca `ovms` registrada y excluida por defecto con `-m "not ovms"`).
- [x] `Makefile` con `setup`, `check`, `datos`, `ovms`, `tablero` y `bench`. Los objetivos cuyo script aún no existe imprimen "pendiente de F-xx" y salen con 0.
- [x] `app/esquemas.py` exactamente como en `docs/ARCHITECTURE.md` > Contratos.
- [x] `app/config.py`: lee `.env` (sin dependencias extra) con valores por defecto de `env_example`.
- [x] Un stub por cada módulo de Contratos (`db`, `redaccion`, `guardia_red`, `politicas`, `herramientas`, `llm`, `agente`, `auditoria`, `metricas`, `modos`) con las firmas exactas, docstring de una línea y `raise NotImplementedError`.
- [x] `pruebas/dobles.py` con `ClienteFalso` (misma interfaz que `ClienteLLM`, respuestas programadas en una lista) y una fábrica de base de datos en memoria.
- [x] `pruebas/test_contratos.py`: importa cada módulo y verifica con `inspect.signature` que las firmas coinciden con las del contrato. Esta prueba se queda para siempre.
- [x] `pruebas/conftest.py` con una fixture `con` que usa `:memory:` y otra `tmp_repo` que cambia el directorio a una carpeta temporal con `datos/` vacío.

## Criterios de aceptación

- [x] `make setup && make check` pasa en una carpeta limpia con Python 3.12.
- [x] `test_contratos.py` pasa y falla si alguien cambia una firma.
- [x] Ningún archivo de `.gitignore` queda en `git status`.
- [x] Las pruebas de stubs aún no implementados no rompen `make check` (se marcan `xfail` con el nombre de la feature dueña).
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
