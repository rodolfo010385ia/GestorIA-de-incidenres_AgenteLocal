---
name: seguridad-local
description: Localidad, redacción de secretos, guardia de salida de red y políticas bloqueada/ajustable del Gestor IA de Incidentes. Úsala en F-04, F-10, las compuertas y cualquier cambio que toque red, secretos o políticas.
---

# Seguridad local

## Lo que se promete (y se demuestra en el video)

- Ningún ticket, log o respuesta sale de la Mac.
- OVMS en `127.0.0.1:8000`, tablero en `127.0.0.1:8501`, nada en `0.0.0.0`.
- La app de Python no puede abrir conexiones fuera de 127.0.0.1.
- Los secretos se redactan antes de llegar al modelo, al tablero y a la auditoría.

## Redacción

Patrones mínimos, cada uno con su tipo en `[REDACTADO:<tipo>]`: `correo`, `ipv4`, `ipv6`, `bearer`, `llave_api` (`sk-…`, `AKIA…`, `ghp_…`, `xox…`), `jwt`, `password` (`password=`, `pwd=`, `contraseña:`), `cadena_conexion` (`postgres://u:p@h`, `mysql://`, `mongodb+srv://`, `Server=…;Password=…`).

- Prueba cada patrón con un positivo y con negativos parecidos (versiones `1.2.3.4` en contexto de versión, fechas, hashes de commit).
- Mide con `scripts/contar_secretos.py` sobre los mismos 14 casos, redacción apagada (solo en base de prueba) y activa.
- Nunca guardes en el repo un secreto real. Los de `datos/` son inventados.

## Guardia de salida

Envuelve `socket.socket.connect`, `socket.create_connection` y `socket.getaddrinfo`. Permite solo los hosts de `politicas.bloqueada.hosts` (127.0.0.1, localhost, ::1). Cualquier otro: `SalidaBloqueada` y una línea `salida_bloqueada` en la auditoría. Se activa al arrancar la app y en `pruebas/conftest.py`.

## Políticas

| Bloqueada (`politicas/bloqueada.yaml`) | Ajustable (`politicas/ajustable.yaml`) |
| --- | --- |
| host, guardia, redacción, herramientas, rutas de lectura y escritura, acciones bloqueadas, severidades que van a humano | umbral de confianza, modo, intervalo N, lote K, máximo de pasos, modelo activo |

`cargar_politicas` rechaza una llave bloqueada dentro del ajustable. El tablero solo escribe el ajustable.

## Revisión rápida de un diff

```bash
git diff <base>..HEAD | grep -nE '0\.0\.0\.0|https?://|requests\.|urllib|socket\.|subprocess|os\.system|eval\('
git diff <base>..HEAD | grep -nE 'Bearer [A-Za-z0-9]|sk-[A-Za-z0-9]{10}|AKIA[0-9A-Z]{12}|BEGIN .*PRIVATE'
```

Cada coincidencia necesita una razón o se corrige.
