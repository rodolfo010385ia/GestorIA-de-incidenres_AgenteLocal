# RB-INT-01 · Intranet (APP-02)

**Aplicación:** Intranet (`APP-02`)
**Dueño:** Equipo Plataforma
**Stack:** Nginx + Python 3.12 + FastAPI + OpenSearch
**Criticidad:** Media

## 1. Usuario sin acceso a módulo de vacaciones (`403 Forbidden`)

### Síntomas
- Un empleado reporta que no ve el módulo de vacaciones tras cambiar de área o puesto.
- El log registra `GET /vacaciones 403` y muestra la lista de `roles=[empleado, consulta]` sin el rol `vacaciones`.

### Verificación
1. Revisar el código HTTP 403 y los roles efectivos del usuario en el log.
2. Consultar historial de cambios de área recientes para confirmar que es un caso estándar de permisos.

### Acción propuesta
- Solicitar al administrador de Intranet el alta del rol `vacaciones` para la cuenta del empleado.

## 2. Búsqueda devuelve documentos viejos (`indexer` atrasado)

### Síntomas
- Los documentos publicados recientemente no aparecen en el buscador interno.
- El log del servicio `indexer` muestra una fecha antigua en `last_full_reindex` y un `queue_backlog` elevado.

### Verificación
1. Localizar las líneas de `indexer: last_full_reindex=` y `queue_backlog=`.
2. Verificar si el trabajo nocturno de indexación falló o quedó pausado.

### Acción propuesta
- Programar y lanzar una reindexación completa fuera de horario laboral para vaciar la cola pendiente.
