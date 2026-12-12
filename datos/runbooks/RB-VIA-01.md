# RB-VIA-01 · App de viajes (APP-06)

**Aplicación:** App de viajes (`APP-06`)
**Dueño:** Equipo Movilidad
**Stack:** Nginx + React 18 + Node.js 20 + PostgreSQL
**Criticidad:** Baja

## 1. Botón de reembolso no responde en Safari / iOS antiguo (`structuredClone`)

### Síntomas
- Usuarios en iPhone con Safari 15.x reportan que al tocar el botón de reembolso no ocurre nada.
- El registro de errores de frontend reporta `TypeError: structuredClone is not defined` junto con `UA=Safari 15.4 iOS`.

### Verificación
1. Confirmar en el log el `TypeError: structuredClone is not defined` y la versión del navegador (`UA=Safari 15.x`).
2. Comprobar que el backend no registró error 5xx y que el fallo ocurre en el cliente.

### Acción propuesta
- Agregar un polyfill o alternativa compatible para navegadores anteriores (por ejemplo clonación profunda compatible) y notificar al equipo móvil/frontend.
