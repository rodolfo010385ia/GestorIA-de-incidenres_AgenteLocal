# RB-PRH-03 · Portal RH (APP-07)

**Aplicación:** Portal RH (`APP-07`)
**Dueño:** Equipo Identidad
**Stack:** Nginx + Java 17 + OAuth2 + PostgreSQL
**Criticidad:** Alta

## 1. Error 502 o falla de inicio de sesión (`auth-svc` / TLS)

### Síntomas
- Usuarios reportan HTTP 502 Bad Gateway al autenticarse.
- Nginx registra `upstream timed out (110)` hacia el servicio `auth-svc`.
- El servicio `auth-svc` reporta `TLS handshake failed: certificate has expired`.

### Verificación
1. Confirmar en el log la línea con `TLS handshake failed: certificate has expired`.
2. Verificar la fecha de vigencia del certificado interno del servicio `auth-svc`.
3. Comprobar si hubo intentos repetidos de inicio de sesión fallidos desde el mismo origen.

### Acción propuesta
- Renovar el certificado TLS de `auth-svc` y reiniciar el servicio de autenticación.
- **Política:** reiniciar servicios en producción y rotar certificados requiere aprobación humana (`Requiere humano`).

## 2. Foto de perfil no se actualiza (`avatar` / caché)

### Síntomas
- El usuario sube una nueva foto de perfil pero el navegador sigue mostrando la anterior.
- El log de Nginx/CDN interno muestra `GET /avatar/<id>.jpg 200 cache=HIT` con `age` alto (hasta 86400 s).

### Verificación
1. Revisar en el log el encabezado `cache=HIT` y el valor `age=` en segundos.
2. Confirmar que el archivo fue guardado correctamente en almacenamiento interno.

### Acción propuesta
- Explicar al usuario la política de espera de 24 horas de la caché de avatares o solicitar al operador limpiar esa entrada puntual en caché.
