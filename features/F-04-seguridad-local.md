# F-04 · Seguridad local

| Campo | Valor |
| --- | --- |
| Tipo | Feature |
| Turno | T05 |
| Agente | Claude/Opus/alto |
| Alterno | OpenAI/Astra/alto (si el principal se queda sin capacidad) |
| Dónde corre | Cualquier lugar |
| Depende de | F-00 |
| Skills | `skills/seguridad-local` |
| Rúbrica y requisitos | Sección 4 (localidad) y 5 (mitigación, políticas); RNF-01 a RNF-04, RNF-09, RNF-10 |
| Estado | en revisión |

## Objetivo

Implementar la redacción de secretos, la guardia de salida a la red y las políticas bloqueada y ajustable. Es la mitigación que se mide antes y después.

## Archivos

Solo estos. Si necesitas otro, anótalo en `MEMORY.md` > Pendientes para el orquestador.

- `app/redaccion.py`
- `app/guardia_red.py`
- `app/politicas.py`
- `politicas/bloqueada.yaml`
- `politicas/ajustable.yaml`
- `pruebas/test_redaccion.py`
- `pruebas/test_guardia_red.py`
- `pruebas/test_politicas.py`

## Tareas

- [x] `redactar`: correos, IPv4 e IPv6, `Bearer …`, llaves tipo `sk-`, `AKIA…`, `ghp_…`, JWT, contraseñas en `password=`/`pwd=`, y cadenas de conexión (`postgres://user:pass@…`, `Server=…;Password=…`). Reemplaza por `[REDACTADO:<tipo>]` y cuenta por tipo. Sin falsos positivos en números de versión ni fechas.
- [x] `activar_guardia`: envuelve `socket.socket.connect`, `socket.create_connection` y `socket.getaddrinfo` para permitir solo los hosts de la política; cualquier otro lanza `SalidaBloqueada` y llama a `auditoria.registrar("salida_bloqueada", host=…)` si existe.
- [x] `politicas/bloqueada.yaml` y `ajustable.yaml` con las llaves de `Politicas`. `cargar_politicas` rechaza llaves bloqueadas en el ajustable y valores fuera de rango.
- [x] `guardar_ajustable` escribe solo llaves ajustables.
- [x] Pruebas con casos positivos y negativos para cada tipo de secreto, con los logs de `datos/logs/`, y una prueba de que `urllib` a `example.com` queda bloqueado mientras `127.0.0.1` pasa.

## Criterios de aceptación

- [x] La redacción deja en cero los secretos de los 14 logs sintéticos (o se documenta el número real). Antes: 821 redacciones (794 ipv4, 18 correo, 5 cadena_conexion, 3 llave_api, 1 bearer); después: 0 con un detector independiente.
- [x] Con la guardia activa, una conexión a un host externo falla en las pruebas y en `scripts/prueba_salida.py` (F-10 lo usa). En las pruebas sí; el script es archivo de F-10 y solo tiene que llamar `activar_guardia()` e intentar `urllib` a un host externo.
- [x] Las pruebas no dependen de tener internet.
- [x] Ninguna llave bloqueada se puede cambiar desde `ajustable.yaml`.
- [x] `make check` en verde.
- [x] `MEMORY.md` actualizado con la lista de cierre de `AGENTS.md`.

## Referencias

- `docs/SDD.md`
- `docs/ARCHITECTURE.md` > Contratos
- `docs/maqueta/index.html`
