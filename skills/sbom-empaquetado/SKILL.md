---
name: sbom-empaquetado
description: Generar el SBOM, empaquetar un release verificable y comprobar que no se filtren modelos, secretos ni logs. Úsala en F-11 y la compuerta C.
---

# SBOM y empaquetado

## SBOM

```bash
source .venv/bin/activate
cyclonedx-py environment -o sbom/python.cdx.json
syft openvino/model_server:2026.5.0 -o cyclonedx-json=sbom/ovms.cdx.json
```

Si `syft` no está instalado, pide al dueño del repositorio que lo instale (`brew install syft`); no lo instales tú. Anota la versión de cada herramienta en el README.

## Paquete

```bash
TAG=v1.0.0
git archive --format=zip --prefix=gestor-ia-incidentes/ -o dist/gestor-ia-incidentes-$TAG.zip $TAG
cd dist && shasum -a 256 gestor-ia-incidentes-$TAG.zip > gestor-ia-incidentes-$TAG.zip.sha256
shasum -a 256 -c gestor-ia-incidentes-$TAG.zip.sha256
```

`scripts/empaquetar.sh` hace lo anterior y falla si el zip contiene `modelos/`, `.env`, `estado.db`, `logs/`, `salidas/`, `*.key` o `*.pem` (`unzip -l` y `grep`).

## Antes de publicar

- `git ls-files | grep -E '^(modelos|logs|salidas)/|\.env$|estado\.db'` no devuelve nada.
- `git grep -nE 'Bearer [A-Za-z0-9]{20}|sk-[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}'` solo encuentra secretos inventados dentro de `datos/` o de pruebas.
- El release en GitHub lo publica el dueño del repositorio; tú dejas el zip, el `.sha256` y las notas en `dist/` (fuera de git).
