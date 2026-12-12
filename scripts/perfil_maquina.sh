#!/usr/bin/env bash
set -euo pipefail

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
mkdir -p "$raiz/salidas"
python3.12 - "$raiz/salidas/perfil_maquina.json" <<'PY'
import json
import platform
import subprocess
import sys
from pathlib import Path


def comando(*args: str) -> str:
    return subprocess.check_output(args, text=True).strip()


arquitectura = platform.machine()
if arquitectura != "x86_64" or platform.system() != "Darwin":
    raise SystemExit("El perfil de F-03 corresponde a una Mac Intel")

pantallas = json.loads(comando("system_profiler", "-json", "SPDisplaysDataType"))
gpu = [
    {
        "modelo": item.get("sppci_model", item["_name"]),
        "vram": item.get("spdisplays_vram") or item.get("spdisplays_vram_shared"),
    }
    for item in pantallas["SPDisplaysDataType"]
]
perfil = {
    "maquina": comando("sysctl", "-n", "hw.model"),
    "arquitectura": arquitectura,
    "cpu": comando("sysctl", "-n", "machdep.cpu.brand_string"),
    "nucleos_fisicos": int(comando("sysctl", "-n", "hw.physicalcpu")),
    "nucleos_logicos": int(comando("sysctl", "-n", "hw.logicalcpu")),
    "ram_bytes": int(comando("sysctl", "-n", "hw.memsize")),
    "gpu": gpu,
    "npu": "ninguna",
    "macos": comando("sw_vers", "-productVersion"),
    "docker": {"cliente": comando("docker", "--version")},
}
try:
    perfil["docker"]["servidor"] = comando("docker", "version", "--format", "{{.Server.Version}}")
    perfil["docker"]["producto"] = comando("docker", "info", "--format", "{{.OperatingSystem}}")
    perfil["docker"]["ram_bytes"] = int(comando("docker", "info", "--format", "{{.MemTotal}}"))
except subprocess.CalledProcessError:
    perfil["docker"]["servidor"] = "no disponible"

informe = json.dumps(perfil, indent=2, ensure_ascii=False) + "\n"
Path(sys.argv[1]).write_text(informe, encoding="utf-8")
print(informe, end="")
PY
