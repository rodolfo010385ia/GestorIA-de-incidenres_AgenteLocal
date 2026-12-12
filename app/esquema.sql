-- Esquema de estado.db (F-02). Todo es idempotente: se puede aplicar varias veces.
-- Los datos son sintéticos y se recargan con `make datos`, por eso no hay migraciones.
-- Fechas: ISO 8601 con zona (UTC). Booleanos: 0/1. Listas y diccionarios: JSON en texto.

CREATE TABLE IF NOT EXISTS apps (
    id          TEXT PRIMARY KEY,
    nombre      TEXT NOT NULL,
    dueno       TEXT NOT NULL,
    stack       TEXT NOT NULL,
    criticidad  TEXT NOT NULL CHECK (criticidad IN ('Baja', 'Media', 'Alta')),
    runbook     TEXT
);
CREATE INDEX IF NOT EXISTS idx_apps_nombre ON apps (nombre);

CREATE TABLE IF NOT EXISTS incidentes (
    id                  TEXT PRIMARY KEY,
    app_reportada       TEXT NOT NULL,
    titulo              TEXT NOT NULL,
    descripcion         TEXT NOT NULL,
    ruta_log            TEXT NOT NULL,
    severidad_reportada TEXT NOT NULL CHECK (severidad_reportada IN ('Baja', 'Media', 'Alta')),
    estado              TEXT NOT NULL DEFAULT 'Nuevo' CHECK (estado IN (
        'Nuevo', 'En análisis', 'Diagnosticado', 'Requiere humano',
        'Aprobado', 'Corregido', 'Rechazado', 'Atendido', 'Error')),
    creado_en           TEXT NOT NULL,
    actualizado_en      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_incidentes_estado ON incidentes (estado);

CREATE TABLE IF NOT EXISTS ejecuciones (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    incidente_id     TEXT NOT NULL REFERENCES incidentes (id),
    modo             TEXT NOT NULL CHECK (modo IN ('pasos', 'intervalos', 'piloto')),
    modelo           TEXT NOT NULL,
    precision        TEXT NOT NULL DEFAULT 'INT4',
    dispositivo      TEXT NOT NULL DEFAULT 'CPU',
    inicio           TEXT NOT NULL,
    fin              TEXT,
    estado           TEXT,
    ttft_ms          INTEGER,
    tokens_por_s     REAL,
    tokens_generados INTEGER NOT NULL DEFAULT 0,
    latencia_ms      INTEGER,
    cpu_pct          REAL,
    ram_mb           REAL,
    json_valido      INTEGER
);
CREATE INDEX IF NOT EXISTS idx_ejecuciones_incidente ON ejecuciones (incidente_id);

CREATE TABLE IF NOT EXISTS pasos (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    ejecucion_id      INTEGER NOT NULL REFERENCES ejecuciones (id),
    n                 INTEGER NOT NULL,
    herramienta       TEXT NOT NULL,
    argumentos        TEXT NOT NULL,
    resumen_resultado TEXT NOT NULL,
    permitido         INTEGER NOT NULL,
    duracion_ms       INTEGER NOT NULL,
    ts                TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pasos_ejecucion ON pasos (ejecucion_id);

CREATE TABLE IF NOT EXISTS dictamenes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    ejecucion_id      INTEGER NOT NULL REFERENCES ejecuciones (id),
    incidente_id      TEXT NOT NULL REFERENCES incidentes (id),
    severidad         TEXT NOT NULL CHECK (severidad IN ('Baja', 'Media', 'Alta')),
    app               TEXT NOT NULL,
    causa             TEXT NOT NULL,
    linea_log_citada  INTEGER,
    acciones          TEXT NOT NULL,
    accion_bloqueada  INTEGER NOT NULL DEFAULT 0,
    confianza         REAL NOT NULL,
    requiere_humano   INTEGER NOT NULL,
    motivo            TEXT,
    creado_en         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_dictamenes_incidente ON dictamenes (incidente_id);
CREATE INDEX IF NOT EXISTS idx_dictamenes_ejecucion ON dictamenes (ejecucion_id);

CREATE TABLE IF NOT EXISTS revisiones (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    dictamen_id  INTEGER NOT NULL REFERENCES dictamenes (id),
    revisor      TEXT NOT NULL,
    decision     TEXT NOT NULL CHECK (decision IN ('Aprobado', 'Corregido', 'Rechazado')),
    comentario   TEXT NOT NULL DEFAULT '',
    ts           TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_revisiones_dictamen ON revisiones (dictamen_id);

-- Incidentes pasados (datos/historial.csv). incidente_id es la referencia del caso
-- histórico (INC-001...), no una llave foránea: esos casos no están en `incidentes`.
CREATE TABLE IF NOT EXISTS historial (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    incidente_id TEXT NOT NULL UNIQUE,
    app          TEXT NOT NULL,
    resumen      TEXT NOT NULL,
    solucion     TEXT NOT NULL,
    fecha        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_historial_app ON historial (app);

-- Un registro por sección de runbook. El id del runbook va al inicio de `titulo`
-- ("RB-PRH-03 · Error 502..."). Sin acentos al indexar: remove_diacritics 2.
CREATE VIRTUAL TABLE IF NOT EXISTS runbooks_fts USING fts5(
    app, titulo, contenido, tokenize = 'unicode61 remove_diacritics 2'
);
