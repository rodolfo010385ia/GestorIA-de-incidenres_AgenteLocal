# Plan de trabajo con varios agentes

Cómo se reparte la construcción del Gestor IA de Incidentes entre los planes de Claude, ChatGPT (OpenAI) y Gemini (Antigravity), trabajando **por turnos en el mismo worktree** y con un orquestador que integra.

## Agentes

Las etiquetas son las que se usan en `MEMORY.md` y en la línea `Agente:` de los commits. Dentro de cada proveedor, el orden es del más capaz al más ligero.

| Proveedor | Herramienta | Modelos (de más a menos capaz) | Esfuerzo |
| --- | --- | --- | --- |
| Claude | Claude Code | Opus, Sonnet, Haiku | bajo, medio, alto |
| OpenAI | ChatGPT / Codex | Astra, Sol, Tierra, Luna | bajo, medio, alto |
| Gemini | Antigravity / Gemini CLI | Hidrogen, Neon, Carbon | bajo, medio, alto |

Formato de etiqueta: `Proveedor/Modelo/esfuerzo`, por ejemplo `OpenAI/Sol/alto`.

Excepción: T17 corre en el canal `video-entregable-5` de Claude Duet, donde no se elige modelo ni esfuerzo. Su etiqueta es `Claude/Duet`.

> Supuesto a confirmar: el orden de capacidad de los modelos de OpenAI y Gemini se tomó del orden en que los listaste. Si alguno es distinto, basta con cambiar esta tabla y la de asignación; las specs no dependen del nombre.

"Esfuerzo" es el nivel de razonamiento que eliges en la herramienta: **bajo** para tareas mecánicas, **medio** para código con contrato claro, **alto** para diseño, seguridad o integración difícil.

## Roles

- **Orquestador (Claude/Sonnet/medio; alterno OpenAI/Sol/medio):** prepara cada turno, revisa el resultado, integra, corre `make check`, actualiza `MEMORY.md`, resuelve "Pendientes para el orquestador" y da el siguiente turno. Es el único que cambia contratos, decisiones y `requirements.txt`. Usa la skill `orquestador-turno`.
- **Compuertas (Claude/Opus/alto; alterno en la tabla de asignación):** tres revisiones profundas en puntos de riesgo (A, B y C). Revisan contratos, seguridad, localidad y avance contra la rúbrica, y ponen un tag.
- **Mantenimiento ligero (Claude/Haiku/bajo):** mover el puntero de turno, ordenar la bitácora o corregir texto cuando no hace falta revisar código.
- **Implementadores:** un agente por feature, según la tabla de abajo.

## Asignación

Criterio: el modelo más capaz va donde un error cuesta más (seguridad, núcleo del agente, integración); los ligeros van a datos, documentos y tareas mecánicas. Cada proveedor recibe trabajo de su punto fuerte: Claude en seguridad, contratos y revisión; OpenAI en lógica de agente, scripts y pruebas; Gemini en volumen de datos, interfaz visual y documentos largos.

| Turno | Feature | Agente | Alterno | Dónde corre | Por qué ese agente |
| --- | --- | --- | --- | --- | --- |
| T01 | F-00 Esqueleto y entorno | OpenAI/Tierra/medio | Gemini/Carbon/medio | Cualquier lugar | Andamiaje con contratos ya escritos; no necesita el modelo más fuerte |
| T02 | F-01 Datos sintéticos | Gemini/Neon/medio | OpenAI/Tierra/medio | Cualquier lugar | Mucho texto coherente (50 apps, 14 logs, runbooks); contexto largo |
| T03 | F-02 Estado en SQLite | Claude/Sonnet/alto | OpenAI/Sol/alto | Cualquier lugar | Transiciones y concurrencia (WAL) donde un error se arrastra a todo |
| T04 | F-03 Modelo y OVMS | OpenAI/Sol/alto | Claude/Sonnet/alto | **Tu Mac con Docker** | Scripts de shell y Docker; requiere ejecutar en tu máquina |
| T05 | F-04 Seguridad local | Claude/Opus/alto | OpenAI/Astra/alto | Cualquier lugar | Redacción, guardia de red y políticas: lo que más pesa en la sección 5 |
| T06 | F-05 Herramientas del agente | Claude/Sonnet/medio | OpenAI/Sol/medio | Cualquier lugar | Contratos claros y pruebas de rutas; sigue el estilo de F-04 |
| T07 | **Compuerta A** | Claude/Opus/alto | OpenAI/Astra/alto | Cualquier lugar | Revisar base, seguridad y herramientas antes del núcleo |
| T08 | F-06 Núcleo del agente | OpenAI/Astra/alto | Claude/Opus/alto | Cualquier lugar (pruebas con dobles) y tu Mac para la prueba real | Bucle de herramientas, reintento de JSON y reglas humanas |
| T09 | F-07 Auditoría y métricas | Gemini/Hidrogen/medio | OpenAI/Sol/medio | Tu Mac para `docker stats` | Módulos acotados con salida estructurada |
| T10 | **Compuerta B** | Claude/Opus/alto | Gemini/Hidrogen/alto | Tu Mac | Primera corrida real de INC-101 de punta a punta |
| T11 | F-08 Modos de ejecución | OpenAI/Sol/medio | Claude/Sonnet/medio | Cualquier lugar | Lógica de cola, intervalos y pausa |
| T12 | F-09 Tablero Streamlit | Gemini/Hidrogen/alto | Claude/Sonnet/alto | Tu Mac | Fidelidad visual con la maqueta; el navegador de Antigravity ayuda a comparar |
| T13 | F-10 Pruebas y benchmark | OpenAI/Sol/alto | Gemini/Hidrogen/alto | **Tu Mac con el modelo** | Tabla de pruebas, reproducibilidad, 1.7B contra 4B, antes y después |
| T14 | **Compuerta C** | Claude/Opus/alto | OpenAI/Astra/alto | Tu Mac | Verificar todo contra la rúbrica antes de empaquetar |
| T15 | F-11 Entrega y soberanía | Gemini/Neon/medio | OpenAI/Tierra/medio | Tu Mac | SBOM, paquete, README, SOVEREIGNTY y RISKS |
| T16 | F-12 Guion del video y evidencias | Gemini/Carbon/medio | Claude/Haiku/medio | Cualquier lugar | Documento a partir de lo ya construido |
| T17 | F-13 Ajuste del guion al desarrollo terminado | Claude/Duet | Gemini/Neon/medio | Claude Duet (canal `video-entregable-5`) | Ahí está el guion de trabajo (Claude Doc) y ese Claude lee el repositorio; el alterno, documento largo |
| T18 | F-14 Script de grabación y narración | OpenAI/Sol/alto | Claude/Sonnet/alto | **Tu Mac** para ensayar y grabar | Scripts y automatización (Playwright, Terminal, Docker, Wi-Fi, ffmpeg) donde un error arruina la toma |

Entre cada turno hay un paso de integración del orquestador (Claude/Sonnet/medio), corto.

## Balance entre tus planes

| Proveedor | Turnos de implementación | Esfuerzo alto | Además |
| --- | --- | --- | --- |
| Claude | 3 (F-02, F-04, F-05) | 2 | Orquestador en cada cambio de turno, 3 compuertas y F-13 en Claude Duet |
| OpenAI | 6 (F-00, F-03, F-06, F-08, F-10, F-14) | 4 | |
| Gemini | 5 (F-01, F-07, F-09, F-11, F-12) | 1 | |

Claude carga la orquestación, así que recibe menos features.

## Si un modelo se queda sin capacidad

Cada turno tiene un **alterno de otro proveedor** con capacidad parecida (columna Alterno), para que una sola suscripción agotada no detenga el trabajo. El prompt de `prompts/turnos/` es el mismo para los dos.

1. **Antes de empezar:** abre la herramienta del alterno con su modelo y esfuerzo y pega el prompt del turno.
2. **A la mitad del turno:** pide al agente principal, si todavía responde, que haga commit y push de lo que lleva y anote en `MEMORY.md` > Notas para el siguiente turno qué falta. Si ya no responde, no pasa nada: el alterno revisa `git log`, `git status` y las casillas de la spec, y retoma.
3. El alterno firma sus commits con su propia etiqueta en la línea `Agente:`, y la bitácora de `MEMORY.md` lo registra.
4. **Orquestador:** si Claude no tiene capacidad, integra Codex con Sol en esfuerzo medio usando `prompts/INTEGRAR.md`.
5. **Compuertas:** el alterno nunca es del mismo proveedor que escribió lo que se revisa. Por eso la compuerta B, que revisa el núcleo hecho con OpenAI, tiene como alterno a Gemini.

Anota cualquier cambio en `MEMORY.md` > Decisiones.

## Orden y dependencias

```mermaid
flowchart LR
  F00[F-00 Esqueleto] --> F01[F-01 Datos]
  F00 --> F02[F-02 SQLite]
  F01 --> F02
  F00 --> F03[F-03 Modelo y OVMS]
  F00 --> F04[F-04 Seguridad]
  F02 --> F05[F-05 Herramientas]
  F04 --> F05
  F05 --> GA{{Compuerta A}}
  GA --> F06[F-06 Agente]
  F03 --> F06
  F06 --> F07[F-07 Auditoría y métricas]
  F07 --> GB{{Compuerta B}}
  GB --> F08[F-08 Modos]
  F08 --> F09[F-09 Tablero]
  F09 --> F10[F-10 Pruebas y bench]
  F10 --> GC{{Compuerta C}}
  GC --> F11[F-11 Entrega]
  F11 --> F12[F-12 Guion y evidencias]
  F12 --> F13[F-13 Ajuste del guion]
  F13 --> F14[F-14 Grabación y narración]
```

Aunque F-03 y F-04 no dependen entre sí, van en turnos separados: un solo worktree, un agente a la vez.

## Cómo corre un turno

1. **Orquestador abre el turno.** Revisa que `make check` esté en verde, actualiza "Turno actual" en `MEMORY.md` a la feature siguiente con estado `listo para iniciar`, y hace commit y push.
2. **Tú abres la herramienta del agente asignado** en la carpeta del repositorio (Claude Code, Codex o Antigravity), eliges el modelo y el esfuerzo de la tabla, y pegas el prompt ROC de ese turno, que está en `prompts/turnos/` (un archivo por turno, con su rol, objetivo, contexto y skills).
3. **El agente trabaja** siguiendo `AGENTS.md` y su spec, y cierra su turno con la lista de cierre.
4. **Orquestador integra.** El agente te entrega al final el prompt del orquestador ya llenado; ábrelo en Claude Code con Sonnet medio y pégalo (respaldo: `prompts/INTEGRAR.md`). Antes de una compuerta, el agente te da el prompt de la compuerta, que integra por sí misma. Revisa el diff contra la spec y los contratos, corrige lo menor o devuelve el turno con notas, cambia la feature a `integrada`, abre el siguiente turno y te entrega el prompt completo de ese turno, listo para pegar.
5. **En cada compuerta**, en lugar del paso 4 normal, se usa `prompts/COMPUERTA.md` con Opus alto y se pone el tag `compuerta-a`, `compuerta-b` o `compuerta-c`.

Si un agente deja el turno roto, el orquestador hace `git revert` de sus commits (no `reset`) y reabre el turno con notas.

## Seguimiento de la rúbrica

| Sección | Puntos | Features que la cubren |
| --- | --- | --- |
| 1 Problema | 15 | F-01, F-03 (perfil de la Mac), F-12, F-13 |
| 2 Diseño | 20 | F-03 (conversión, HARDWARE_PLAN), docs/ARCHITECTURE.md, F-12, F-13 |
| 3 Demo | 25 | F-06, F-08, F-09, F-11 (instalación desde README), F-12, F-13 (guion final), F-14 (toma a tiempo) |
| 4 Evidencia | 20 | F-04 (guardia), F-07 (auditoría, métricas), F-10 (tabla de pruebas, caso fallido), F-14 (puertos y Wi-Fi apagado en la toma) |
| 5 Riesgos | 20 | F-04 (mitigación y políticas), F-10 (antes y después), F-11 (SBOM, paquete, SOVEREIGNTY) |
| Requisitos del video | — | F-13 (5 a 8 minutos, en orden), F-14 (video final con narración) |
