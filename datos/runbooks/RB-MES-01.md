# RB-MES-01 · Mesa de ayuda (APP-08)

**Aplicación:** Mesa de ayuda (`APP-08`)
**Dueño:** Equipo Soporte TI
**Stack:** Nginx + Python 3.12 + Django + Postfix
**Criticidad:** Media

## 1. No llegan correos de notificación (`smtp-relay` cuota diaria)

### Síntomas
- Los usuarios y agentes no reciben avisos de tickets nuevos o actualizados.
- El log del servicio de correo muestra `smtp-relay: 452 4.5.3 daily quota exceeded (5000)` y mensajes acumulados en cola (`en_cola=...`).

### Verificación
1. Confirmar el error `452 4.5.3 daily quota exceeded` y el conteo `enviados_hoy` / `en_cola`.
2. Descartar bucles de notificaciones revisando si hubo un pico anormal de tickets o alertas masivas.

### Acción propuesta
- Programar el reenvío de la cola retenida después de medianoche (cuando se reinicia la cuota) y solicitar aumento de cuota diaria al equipo de correo interno.
