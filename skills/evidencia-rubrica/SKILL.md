---
name: evidencia-rubrica
description: Qué evidencia pide la rúbrica de la Unidad 5 (Agentic AI) para el nivel Excelente y dónde la produce este repositorio. Úsala en F-01, F-07, F-10, F-12 y en las compuertas.
---

# Evidencia para la rúbrica

Rúbrica: 5 secciones, 100 puntos, video de 5 a 8 minutos en este orden.

| Sección | Puntos | Para "Excelente" se debe ver | Dónde sale |
| --- | --- | --- | --- |
| 1 Problema | 15 | Situación, brecha, impacto y necesidad; afirmación de localidad precisa; perfil de la máquina (CPU, GPU/NPU, RAM) | SDD, `scripts/perfil_maquina.sh`, guion |
| 2 Diseño | 20 | Recorrido de una solicitud por el diagrama; por qué ese modelo, precisión, runtime y dispositivo; estimación de memoria; opción de nube si no cupiera; model card, comando de optimum-cli/NNCF, tamaño antes y después, `HARDWARE_PLAN.md` | `docs/ARCHITECTURE.md`, `HARDWARE_PLAN.md`, F-03 |
| 3 Demo | 25 | Una toma: instalar desde el README, terminar la tarea principal (INC-101), uso del dispositivo y latencia en pantalla | README, tablero, Monitor de Actividad, `docker stats` |
| 4 Evidencia | 20 | Puertos expuestos, tarea repetida con red restringida, log de auditoría JSON, tabla de 4 categorías (comportamiento, localidad, hardware, runtime) más reproducibilidad, un caso fallido con su ajuste, conteo de componentes locales (8 de 12) | `lsof`, Wi-Fi apagado, `logs/audit.jsonl`, `docs/RESULTADOS.md` |
| 5 Riesgos | 20 | Una mitigación con antes y después en los mismos casos, SBOM, `SOVEREIGNTY.md` con decisión de liberación, paquete verificado, política como configuración (bloqueada y ajustable), 2 aprendizajes y 1 limitación | `scripts/contar_secretos.py`, `sbom/`, `SOVEREIGNTY.md`, `RISKS.md`, `politicas/` |

## Entrega

- Repositorio público (abrir sin pedir acceso) con README, `env_example` y SBOM.
- Sin modelos, `.env`, llaves ni logs.

## Cómo reportar resultados

- Números reales, aunque no sean buenos. Un resultado honesto con su explicación vale más que uno maquillado.
- Cada cifra con su fuente: comando, archivo y fecha.
- Si algo no se probó, decirlo y decir qué riesgo deja.
