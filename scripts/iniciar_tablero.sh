#!/usr/bin/env bash
set -euo pipefail

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$raiz"

export PYTHONPATH="$raiz"
export STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
exec "$raiz/.venv/bin/streamlit" run "$raiz/app/tablero.py" \
    --server.address 127.0.0.1 \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false
