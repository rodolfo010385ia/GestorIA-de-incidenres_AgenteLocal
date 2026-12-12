#!/usr/bin/env bash
set -euo pipefail

# Empaqueta una referencia de git (tag o commit) en dist/, genera su SHA-256,
# verifica la suma y comprueba que no se incluyan modelos, secretos ni logs.
# Uso: scripts/empaquetar.sh [tag-o-ref]

ref="${1:-HEAD}"
if [[ $# -gt 1 ]]; then
    echo "Uso: $0 [tag-o-ref]" >&2
    exit 2
fi

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$raiz"

if ! git rev-parse --verify "${ref}^{tree}" >/dev/null 2>&1; then
    echo "Referencia de git no válida: $ref" >&2
    exit 1
fi

if [[ "$ref" == "HEAD" ]]; then
    etiqueta="$(git describe --tags --exact-match HEAD 2>/dev/null || git rev-parse --short HEAD)"
else
    etiqueta="${ref//\//-}"
fi

dist_dir="$raiz/dist"
mkdir -p "$dist_dir"

zip_nombre="gestor-ia-incidentes-${etiqueta}.zip"
zip_ruta="${dist_dir}/${zip_nombre}"
sha_nombre="${zip_nombre}.sha256"

git archive \
    --format=zip \
    --prefix="gestor-ia-incidentes/" \
    -o "$zip_ruta" \
    "$ref"

# Comprueba con unzip -l que no entren archivos excluidos por seguridad o tamaño.
prohibidos_regex='gestor-ia-incidentes/(modelos/|logs/|salidas/|dist/|\.venv/|(\.env|estado\.db(-wal|-shm|-journal)?)$)|(^|/)(\.env|estado\.db)$|\.(key|pem)$'
if unzip -l "$zip_ruta" | awk 'NR>3 {print $NF}' | grep -E "$prohibidos_regex" >/dev/null 2>&1; then
    echo "ERROR: El paquete contiene archivos prohibidos:" >&2
    unzip -l "$zip_ruta" | awk 'NR>3 {print $NF}' | grep -E "$prohibidos_regex" >&2
    rm -f "$zip_ruta"
    exit 1
fi

(
    cd "$dist_dir"
    shasum -a 256 "$zip_nombre" > "$sha_nombre"
    shasum -a 256 -c "$sha_nombre"
)

echo "Paquete verificado: dist/${zip_nombre}"
echo "SHA-256:            dist/${sha_nombre}"
