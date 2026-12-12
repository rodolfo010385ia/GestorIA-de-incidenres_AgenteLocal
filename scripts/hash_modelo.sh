#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || ! ${1:-} =~ ^(modelos/)?[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
    echo "Uso: $0 modelos/<modelo-convertido>" >&2
    exit 2
fi
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$raiz/modelos/${1#modelos/}"
test -s openvino_model.bin

export LC_ALL=C
find . -type f -print0 | sort -z | xargs -0 shasum -a 256
