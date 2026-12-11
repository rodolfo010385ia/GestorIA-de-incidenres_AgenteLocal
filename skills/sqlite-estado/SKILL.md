---
name: sqlite-estado
description: Reglas para leer y escribir el estado del Gestor IA de Incidentes en SQLite (WAL, transacciones, transiciones de estado, FTS5). Úsala en F-02, F-08 y siempre que toques app/db.py o consultas SQL.
---

# Estado en SQLite

- Una sola base: `estado.db` (fuera de git). Las pruebas usan `:memory:` o una ruta temporal.
- Abre siempre con `db.conectar()`: activa `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000` y `row_factory=sqlite3.Row`.
- Parámetros siempre con `?`; nunca construyas SQL con f-strings a partir de datos.
- Cada cambio de estado va en `with con:` (una transacción) y pasa por `db.cambiar_estado`, que valida la tabla de transiciones de `docs/ARCHITECTURE.md`. Nadie hace `UPDATE incidentes SET estado=…` fuera de `db.py`.
- Para tomar un incidente de la cola sin que dos modos tomen el mismo:

```sql
UPDATE incidentes SET estado='En análisis', actualizado_en=?
WHERE id=? AND estado='Nuevo';
-- si rowcount == 0, otro proceso ya lo tomó
```

- FTS5 para runbooks: `CREATE VIRTUAL TABLE runbooks_fts USING fts5(app, titulo, contenido)`. Busca con `MATCH ?` y `bm25(runbooks_fts)`; escapa la consulta del modelo envolviendo cada palabra en comillas dobles.
- Fechas en ISO 8601 con zona (`datetime.now(timezone.utc).isoformat()`); el tablero las muestra en `America/Mexico_City`.
- Al arrancar cualquier modo: `db.recuperar_en_analisis(con)` (RF-17).
- Si cambias el esquema, cambia `app/esquema.sql` y agrega una prueba; no hay migraciones porque los datos son sintéticos y se recargan con `make datos`.
