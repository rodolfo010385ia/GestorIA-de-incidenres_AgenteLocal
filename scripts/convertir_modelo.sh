#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 || ! ${2:-} =~ ^(modelos/)?[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
    echo "Uso: $0 Qwen/Qwen3-{4B,1.7B} modelos/<salida>" >&2
    exit 2
fi
case "$1" in
    Qwen/Qwen3-4B) revision=1cfa9a7208912126459214e8b04321603b3df60c ;;
    Qwen/Qwen3-1.7B) revision=70d244cc86ccca08cf5af4e1e306ecf908b1ad5e ;;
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

docker run --rm --platform linux/amd64 --name "gestor-ia-convertir-$salida" -i \
    --mount "type=bind,source=$modelos,target=/modelos" \
    -e HF_HOME=/modelos/.cache/huggingface -e HF_HUB_DISABLE_TELEMETRY=1 \
    -e HF_HUB_OFFLINE -e HF_HUB_DISABLE_IMPLICIT_TOKEN=1 -e DO_NOT_TRACK=1 \
    -e "HF_XET_FIXED_DOWNLOAD_CONCURRENCY=${HF_XET_FIXED_DOWNLOAD_CONCURRENCY:-8}" \
    -e PIP_DISABLE_PIP_VERSION_CHECK=1 -e PIP_CACHE_DIR=/modelos/.cache/pip \
    -e OMP_NUM_THREADS=2 -e MKL_NUM_THREADS=2 \
    python:3.13-slim bash -s -- "$1" "$revision" "/modelos/${temporal##*/}" <<'CONTENEDOR'
set -euo pipefail
modelo="$1"
revision="$2"
salida="$3"
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
python -m pip install 'optimum-intel[openvino]==2.4.0'
opt_in_out --opt_out

origen="$(python - "$modelo" "$revision" <<'PY'
import sys
from huggingface_hub import snapshot_download

print(snapshot_download(
    repo_id=sys.argv[1],
    revision=sys.argv[2],
    token=False,
    max_workers=2,
    allow_patterns=["*.safetensors", "*.json", "*.jinja", "*.txt", "*.model", "LICENSE*"],
))
PY
)"
echo "Antes de convertir (${origen##*/}):"
du -shL "$origen"

HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 optimum-cli export openvino \
    --model "$origen" --task text-generation-with-past \
    --weight-format int4 --sym --group-size 128 --ratio 1.0 "$salida"

test -s "$salida/openvino_model.xml"
test -s "$salida/openvino_model.bin"
test -s "$salida/openvino_tokenizer.xml"
test -s "$salida/openvino_detokenizer.xml"
python - "$salida/config.json" <<'PY'
import json
import sys
from pathlib import Path

archivo = Path(sys.argv[1])
config = json.loads(archivo.read_text(encoding="utf-8"))
config["max_position_embeddings"] = min(config["max_position_embeddings"], 4096)
archivo.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PY
if [[ -f "$origen/LICENSE" ]]; then
    cp "$origen/LICENSE" "$salida/LICENSE"
fi
printf '%s %s\n' "$modelo" "${origen##*/}" > "$salida/origen.txt"
python -m pip freeze > "$salida/versiones-conversion.txt"
CONTENEDOR

chmod 755 "$temporal"
mv "$temporal" "$modelos/$salida"
echo "Después de convertir:"
du -sh "$modelos/$salida"
