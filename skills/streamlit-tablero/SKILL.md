---
name: streamlit-tablero
description: Construir el tablero Streamlit del Gestor IA de Incidentes fiel a la maqueta (tema galáctico, día/noche, panel de máquina, bandeja humana, modos). Úsala en F-09 o al cambiar app/tablero.py o app/estilo.css.
---

# Tablero Streamlit

## Referencia

`docs/maqueta/index.html` es la interfaz aprobada. Ábrela en el navegador y tenla al lado mientras trabajas. Lo que no se pueda igualar en Streamlit se anota en `MEMORY.md` como diferencia aceptada.

## Distribución

- **Barra lateral (panel izquierdo):** modelo, precisión, runtime (OVMS 2026.5.0), dispositivos (CPU en uso; GPU "no usada"; NPU "no disponible"), uso de CPU y RAM con barras, y datos de la máquina. `st.fragment(run_every=1)` con `metricas.instantanea()`.
- **Arriba:** título "Gestor IA de Incidentes", selector de luna y sol en la esquina superior derecha (dos botones con ícono y `help`), KPIs (en cola, en análisis, requieren humano, atendidos) y "Última respuesta" (tiempo al primer token, tokens por segundo, tokens, latencia).
- **Controles:** modo (Por pasos, Por intervalos, Piloto automático), Siguiente, Pausa, Cada (s), Incidentes por intervalo, umbral de confianza, Agregar incidente.
- **Centro:** tabla de incidentes con filtro por estado y búsqueda; al elegir uno, detalle con dictamen, confianza, herramientas usadas y botón Ver log (pasos con tiempos, con opción de copiar).
- **Bandeja de intervención humana:** casos `Requiere humano` con su motivo y botones Aprobar, Corregir (abre edición del dictamen) y Rechazar.

## Estilo

- Noche: fondo azul muy oscuro con un degradado sutil y estrellas tenues en CSS, tarjetas con borde fino y acento cian; serio, sin animaciones que distraigan.
- Día: fondo claro, mismos acentos con más contraste.
- Todo el CSS en `app/estilo.css`, inyectado con `st.markdown("<style>…</style>", unsafe_allow_html=True)`. Variables CSS para los dos temas.
- Sin fuentes ni scripts de CDNs. Usa fuentes del sistema.
- Controles de 44 px o más y foco visible.

## Estado de la sesión

- `st.session_state` para incidente seleccionado, tema y pausa.
- La preferencia de tema se guarda en `salidas/preferencias.json` (RF-16).
- El piloto automático corre en un hilo con `threading.Event` para pausar; el tablero solo lee SQLite.

## Arranque

```bash
streamlit run app/tablero.py --server.address 127.0.0.1 --server.port 8501 \
  --browser.gatherUsageStats false
```

## Prueba

`streamlit.testing.v1.AppTest.from_file("app/tablero.py")` con base de prueba y `ClienteFalso`: carga, selecciona INC-101, ve el detalle, aprueba y comprueba `salidas/INC-101.json`.
