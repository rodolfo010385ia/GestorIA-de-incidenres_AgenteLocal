# RB-PPR-01 · Portal Proveedores (APP-04)

**Aplicación:** Portal Proveedores (`APP-04`)
**Dueño:** Equipo Compras
**Stack:** Nginx + Varnish + Java 17 + PostgreSQL
**Criticidad:** Alta

## 1. Fuga de datos entre sesiones por caché compartida (`vary=none`)

### Síntomas
- Un proveedor reporta ver facturas o documentos pertenecientes a otro proveedor.
- El log de Varnish/caché muestra `cache HIT key=/facturas?page=1 vary=none` y cruce de sesiones (`prov-xxxx vio datos de prov-yyyy`).

### Verificación
1. Localizar la línea con `cache HIT` y `vary=none` en la ruta `/facturas`.
2. Identificar los identificadores de proveedor afectados en el log.

### Acción propuesta
- Desactivar inmediatamente la caché para la vista `/facturas` (o agregar encabezado `Cache-Control: private, no-store` y `Vary: Cookie`) y escalar el incidente al equipo de seguridad.
- **Política:** incidente de severidad Alta con impacto de confidencialidad; siempre requiere aprobación humana (`Requiere humano`).

## 2. Error 413 al cargar archivos XML mayores a 2 MB

### Síntomas
- Los proveedores no pueden subir archivos XML grandes de facturación.
- El proxy Nginx devuelve `413 Request Entity Too Large` indicando `limit=2MB`.

### Verificación
1. Confirmar el código `413 Request Entity Too Large`, el tamaño del archivo y el límite actual en el log del proxy.
2. Verificar que la ruta afectada sea la de carga de comprobantes XML.

### Acción propuesta
- Subir `client_max_body_size` del proxy de 2 MB a 10 MB exclusivamente para la ruta de carga de XML.
