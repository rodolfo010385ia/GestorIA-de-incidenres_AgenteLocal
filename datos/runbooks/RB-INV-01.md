# RB-INV-01 · Inventario (APP-09)

**Aplicación:** Inventario (`APP-09`)
**Dueño:** Equipo Operaciones
**Stack:** Nginx + Go 1.22 + RabbitMQ + PostgreSQL
**Criticidad:** Media

## 1. Existencias duplicadas tras sincronizar (`sync-worker` sin idempotencia)

### Síntomas
- Algunos SKUs aparecen con el doble de unidades sumadas después de una sincronización con almacén.
- El log muestra reintentos de `sync-worker` sobre el mismo mensaje (`retry 1/3`, `retry 2/3`) y aplicación repetida de stock (`stock SKU-xxxxx +N +N`).

### Verificación
1. Localizar los reintentos de `sync-worker` para el mismo `msg=SKU-...` y confirmar el incremento duplicado en el log.
2. Revisar el historial para verificar si existen incidentes previos por falta de clave de idempotencia en el consumidor RabbitMQ.

### Acción propuesta
- Corregir manualmente las existencias de los SKUs afectados previa validación operativa y abrir bug de alta prioridad para implementar idempotencia en `sync-worker`.
