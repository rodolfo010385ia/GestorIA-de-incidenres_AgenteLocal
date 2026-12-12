#!/usr/bin/env bash
set -euo pipefail

modelo="${1:-qwen3-4b}"
if [[ $# -gt 1 || ( "$modelo" != qwen3-4b && "$modelo" != qwen3-1.7b ) ]]; then
    echo "Uso: $0 [qwen3-4b|qwen3-1.7b]" >&2
    exit 2
fi
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
ruta="$modelo-int4-ov"
imagen="openvino/model_server:2026.5.0"
nombre="ovms"
api="http://127.0.0.1:8000/v3/models"

if [[ ! -s "$raiz/modelos/$ruta/openvino_model.bin" ]]; then
    echo "Falta el modelo convertido en modelos/$ruta" >&2
    exit 1
fi

# Docker puede responder a stop antes de retirar el contenedor creado con --rm.
for (( intento = 1; intento <= 10; intento++ )); do
    datos="$(docker container inspect --format \
        '{{.State.Status}} {{.HostConfig.AutoRemove}} {{index .Config.Labels "gestor-ia.modelo"}}' \
        "$nombre" 2>/dev/null)" || break
    read -r estado retiro etiqueta <<< "$datos"
    if [[ "$retiro" != true || ( "$etiqueta" != qwen3-4b && "$etiqueta" != qwen3-1.7b ) ||
        ( "$estado" != exited && "$estado" != removing ) ]]; then
        break
    fi
    sleep 1
done

if docker container inspect "$nombre" >/dev/null 2>&1; then
    identidad="$(docker container inspect --format \
        '{{.Config.Image}} {{index .Config.Labels "gestor-ia.modelo"}} {{.State.Running}}' "$nombre")"
    if [[ "$identidad" != "$imagen $modelo true" ]] ||
        [[ "$(docker port "$nombre" 8000/tcp)" != "127.0.0.1:8000" ]]; then
        echo "El nombre $nombre ya está ocupado. Revisa el contenedor antes de reemplazarlo." >&2
        exit 1
    fi
else
    docker run -d --rm --pull=never --name "$nombre" --label "gestor-ia.modelo=$modelo" \
        -p 127.0.0.1:8000:8000 \
        --mount "type=bind,source=$raiz/modelos/$ruta,target=/modelo,readonly" \
        "$imagen" --rest_port 8000 --model_name "$modelo" --model_path /modelo \
        --task text_generation --target_device CPU --tool_parser hermes3 --pipeline_type LM_CB \
        --max_num_seqs 1 --max_num_batched_tokens 4096 --metrics_enable
fi

for (( intento = 1; intento <= 60; intento++ )); do
    if respuesta="$(curl -q --noproxy '*' -fsS --max-time 2 "$api" 2>/dev/null)" &&
        python3.12 -c 'import json, sys
modelos = json.load(sys.stdin)["data"]
sys.exit(not any(modelo["id"] == sys.argv[1] for modelo in modelos))' "$modelo" \
            <<< "$respuesta" 2>/dev/null; then
        printf '%s\n' "$respuesta"
        exit 0
    fi
    if [[ "$(docker inspect --format '{{.State.Running}}' "$nombre" 2>/dev/null)" != true ]]; then
        echo "OVMS se detuvo antes de cargar $modelo" >&2
        exit 1
    fi
    sleep 2
done
echo "OVMS no anunció $modelo en $api. Revisa docker logs $nombre." >&2
exit 1
