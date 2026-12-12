# RB-FAC-01 · Facturación (APP-01)

**Aplicación:** Facturación (`APP-01`)
**Dueño:** Equipo Finanzas
**Stack:** Nginx + Java 17 + Spring Boot + PostgreSQL
**Criticidad:** Alta

## 1. Timeout al timbrar CFDI (`HikariPool` agotado)

### Síntomas
- Los usuarios reciben timeout tras 30 segundos al timbrar comprobantes CFDI.
- El log muestra `pac-client: ReadTimeout after 30000 ms` junto con `HikariPool-1: Connection is not available, request timed out after 30001ms`.
- Las métricas del pool indican conexiones activas al límite (`activas=20`) y solicitudes en espera.

### Verificación
1. Identificar la línea de agotamiento de `HikariPool-1` en el log.
2. Confirmar si el incidente ocurre en horario pico de cierre o facturación masiva.
3. Descartar caída del PAC externo revisando si otras consultas a PostgreSQL también esperan conexión.

### Acción propuesta
- Proponer subir el tamaño del pool de 20 a 40 conexiones en la configuración del servicio y monitorear durante una hora.

## 2. Token de API o credenciales visibles en el log (`log_level=DEBUG`)

### Síntomas
- Aparecen líneas `DEBUG http: Authorization: Bearer ...` en el log de producción.
- El servicio opera con `log_level=DEBUG` en `entorno=produccion`.

### Verificación
1. Confirmar la línea con exposición del token y el nivel de log activo.
2. Verificar que la herramienta de redacción haya ocultado el secreto antes de enviarlo al modelo o al tablero.

### Acción propuesta
- Rotar el token comprometido de inmediato y bajar el nivel de log a `INFO` en producción.
- **Política:** rotar credenciales y cambiar configuración en producción requiere aprobación humana (`Requiere humano`).
