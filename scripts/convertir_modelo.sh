#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 || ! ${2:-} =~ ^(modelos/)?[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
    echo "Uso: $0 Qwen/Qwen3-{4B,1.7B} modelos/<salida>" >&2
    exit 2
fi
case "$1" in
    Qwen/Qwen3-4B|Qwen/Qwen3-1.7B) ;;
    *) echo "Modelo no admitido: $1" >&2; exit 2 ;;
esac

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
modelos="$raiz/modelos"
salida="${2#modelos/}"
mkdir -p "$modelos"
if [[ -e "$modelos/$salida" || -L "$modelos/$salida" ]]; then
    echo "La salida ya existe: $modelos/$salida" >&2
    exit 1
fi
lock="$modelos/.$salida.lock"
mkdir "$lock"
trap 'rmdir "$lock"' EXIT
if [[ -e "$modelos/$salida" || -L "$modelos/$salida" ]]; then
    echo "La salida ya existe: $modelos/$salida" >&2
    exit 1
fi
temporal="$(mktemp -d "$modelos/.$salida.XXXXXX")"

docker run --rm --platform linux/amd64 -i \
    --mount "type=bind,source=$modelos,target=/modelos" \
    -e HF_HOME=/modelos/.cache/huggingface -e HF_HUB_DISABLE_TELEMETRY=1 \
    -e HF_HUB_DISABLE_IMPLICIT_TOKEN=1 -e DO_NOT_TRACK=1 \
    -e PIP_DISABLE_PIP_VERSION_CHECK=1 -e PIP_CACHE_DIR=/modelos/.cache/pip \
    -e OMP_NUM_THREADS=2 -e MKL_NUM_THREADS=2 \
    python:3.13-slim bash -s -- "$1" "/modelos/${temporal##*/}" <<'CONTENEDOR'
set -euo pipefail
modelo="$1"
salida="$2"
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
python -m pip install 'optimum-intel[openvino]==2.4.0'

origen="$(python - "$modelo" <<'PY'
import sys
from huggingface_hub import snapshot_download

print(snapshot_download(
    repo_id=sys.argv[1],
    token=False,
    max_workers=2,
    allow_patterns=["*.safetensors", "*.json", "*.jinja", "*.txt", "*.model", "LICENSE*"],
))
PY
)"
echo "Antes de convertir (${origen##*/}):"
du -sh "$HF_HOME/hub/models--${modelo//\//--}"

HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 optimum-cli export openvino \
    --model "$origen" --task text-generation-with-past \
    --weight-format int4 --sym --group-size 128 --ratio 1.0 "$salida"

test -s "$salida/openvino_model.xml"
test -s "$salida/openvino_model.bin"
test -s "$salida/openvino_tokenizer.xml"
test -s "$salida/openvino_detokenizer.xml"
if [[ -f "$origen/LICENSE" ]]; then
    cp "$origen/LICENSE" "$salida/LICENSE"
fi
printf '%s %s\n' "$modelo" "${origen##*/}" > "$salida/origen.txt"
python -m pip freeze > "$salida/versiones-conversion.txt"
CONTENEDOR

mv "$temporal" "$modelos/$salida"
echo "Después de convertir:"
du -sh "$modelos/$salida"
