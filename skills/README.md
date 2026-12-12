# Skills compartidas

Instrucciones reutilizables para los agentes. Claude Code las carga solo desde `.claude/skills/` (enlace a esta carpeta). Codex y Antigravity deben leer el `SKILL.md` que su spec indique.

| Skill | Para qué | Specs que la usan |
| --- | --- | --- |
| `orquestador-turno` | Abrir, integrar y cerrar turnos | F-00, compuertas, orquestador |
| `ovms-modelo` | Convertir y servir Qwen3 con OVMS en la Mac | F-03, F-06, F-14, compuerta B |
| `sqlite-estado` | Estado, transacciones y FTS5 | F-02, F-08 |
| `herramienta-segura` | Herramientas del agente sin efectos indebidos | F-05, F-06 |
| `seguridad-local` | Redacción, guardia de red y políticas | F-04, F-10, compuertas |
| `streamlit-tablero` | Tablero fiel a la maqueta | F-09 |
| `evidencia-rubrica` | Qué pide la rúbrica y dónde sale | F-01, F-07, F-10, F-12, F-13, F-14, compuertas |
| `sbom-empaquetado` | SBOM y paquete verificado | F-11 |
