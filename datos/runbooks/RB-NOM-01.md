# RB-NOM-01 · Nómina (APP-05)

**Aplicación:** Nómina (`APP-05`)
**Dueño:** Equipo RRHH
**Stack:** Nginx + Java 17 + Quartz + Oracle
**Criticidad:** Alta

## 1. Recibos duplicados o con fecha de pago incorrecta (`cierre_quincena` concurrente)

### Síntomas
- Los empleados reciben recibos duplicados o con fecha de pago inconsistente tras el proceso nocturno.
- El log registra dos inicios casi simultáneos de `cron cierre_quincena` con distinto `pid` y `recibos_generados=2 x ...`.

### Verificación
1. Buscar en el log los arranques duplicados de `cron cierre_quincena` y verificar los `pid`.
2. Confirmar el conteo de lotes generados (`recibos_generados`).
3. Revisar si faltó el candado distribuido (lock) en el scheduler Quartz.

### Acción propuesta
- Anular el segundo lote generado, volver a emitir los recibos del periodo y revisar el bloqueo de exclusión mutua del cron.
- **Política:** anular lotes de nómina y reemitir recibos en producción requiere aprobación humana (`Requiere humano`).
