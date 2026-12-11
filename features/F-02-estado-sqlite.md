# F-02 · Estado en SQLite

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T03 |
| Agente | Claude/Sonnet/alto |
| Alterno | OpenAI/Sol/alto (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | F-00, F-01 |
| Skills | `skills/sqlite-estado` |
| Rúbrica y requisitos | Sección 2 (diseño) y 3 (demo); RF-01, RF-02, RF-10, RF-17 |
| Estado | pendiente |

## Objetivo

Implementar `app/db.py`: el esquema, la carga de datos, las transiciones de estado y las consultas que usan el agente y el tablero.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/db.py`
- `app/esquema.sql`
- `scripts/cargar_datos.py`
- `pruebas/test_db.py`

## Tareas

- [ ] Esquema con las tablas del SDD > Modelo de datos, llaves foráneas e índices por `estado` y `incidente_id`. `runbooks_fts` como tabla virtual FTS5.
- [ ] `conectar` activa `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000` y `row_factory`.
- [ ] `cargar_semilla` es idempotente: correrla dos veces no duplica filas.
- [ ] `cambiar_estado` valida contra la tabla de transiciones de `docs/ARCHITECTURE.md` en una transacción y llama a `auditoria.registrar` (con un `try` que no falle mientras F-07 no exista).
- [ ] `recuperar_en_analisis` (RF-17) y `kpis`.
- [ ] `scripts/cargar_datos.py` y el objetivo `make datos`.
- [ ] Pruebas: cada transición válida e inválida, idempotencia de la carga, búsqueda FTS, y que dos conexiones (una escribe, otra lee) funcionan en WAL.

## Criterios de aceptación

- [ ] Todas las funciones del contrato implementadas y probadas; quitar sus `xfail`.
- [ ] `make datos` crea `estado.db` con 50 apps y 14 incidentes en `Nuevo`.
- [ ] Una transición no permitida lanza `TransicionInvalida` y no cambia nada.
- [ ] Cobertura de `app/db.py` mayor a 85 % (`pytest --cov` si está disponible; si no, listar pruebas por función).
- [ ] `make check` en verde.
- [ ] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
