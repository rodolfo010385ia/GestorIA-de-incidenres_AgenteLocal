# RB-CRM-01 · CRM Ventas (APP-03)

**Aplicación:** CRM Ventas (`APP-03`)
**Dueño:** Equipo Comercial
**Stack:** Nginx + Node.js 20 + Express + PostgreSQL
**Criticidad:** Media

## 1. Exportación a Excel vacía por diferencia de zona horaria (UTC vs México)

### Síntomas
- Al exportar ventas del día en curso, el archivo Excel se descarga con 0 filas.
- El log de `export-job` muestra `rows=0` con un rango `filtro_fecha` en `UTC` (`Z`) mientras el usuario está en `America/Mexico_City`.

### Verificación
1. Confirmar en el log `export-job: rows=0` y las zonas horarias `TZ servidor=UTC` y `TZ usuario=America/Mexico_City`.
2. Verificar que existen registros del día cuando se amplía el rango de fechas en 6 horas.

### Acción propuesta
- Documentar el filtro manual con rango extendido para el usuario y abrir un bug al equipo del CRM para corregir la conversión de zona horaria.

## 2. Usuario bloqueado tras 3 intentos fallidos (`lockout`)

### Síntomas
- El usuario no puede entrar al CRM y ve mensaje de cuenta bloqueada.
- El log registra `auth: lockout` con `intentos=3`.

### Verificación
1. Confirmar en el log el evento `auth: lockout` y el conteo de 3 intentos.
2. Descartar fuerza bruta verificando que los intentos provienen de una IP interna habitual.

### Acción propuesta
- Confirmar que es un bloqueo normal por política de contraseñas y enviar al usuario el enlace estándar de desbloqueo.
