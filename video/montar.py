"""Alinea la narración de cada escena con los tiempos de la toma continua."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

SALIDA = Path(__file__).resolve().parent / "salida"
INICIO_INTRO = (0, 25, 60, 85, 110, 130)
INICIO_CIERRE = (0, 25, 50, 70)


def segundos(valor: str) -> Decimal:
    tiempo = Decimal(valor)
    if not tiempo.is_finite() or tiempo < 0:
        raise ValueError("Los tiempos deben ser números finitos y no negativos.")
    return tiempo


def leer_marcas(ruta: Path, inicio_toma: Decimal) -> dict[int, Decimal]:
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    if (
        not filas
        or any(f["estado"] != "ok" for f in filas)
        or filas[0]["accion"] != "listar"
        or filas[-1]["accion"] != "fin"
    ):
        raise ValueError("Usa el CSV de una toma completa que haya terminado correctamente.")
    marcas = {i: Decimal(s) for i, s in enumerate(INICIO_INTRO, 1)}
    escenas = {}
    anterior = Decimal(0)
    for fila in filas:
        escena = int(fila["escena"])
        real = segundos(fila["segundo_real"])
        visible = segundos(fila.get("segundo_visible", fila["segundo_real"]))
        fin = segundos(fila["segundo_fin"])
        if not 7 <= escena <= 13 or not anterior <= real <= visible <= fin:
            raise ValueError("Los tiempos de las acciones deben estar ordenados.")
        anterior = fin
        escenas.setdefault(escena, inicio_toma + visible)
    if list(escenas) != list(range(7, 14)):
        raise ValueError("El CSV debe incluir las siete escenas de la toma en orden.")
    marcas.update(escenas)
    fin_toma = inicio_toma + anterior
    marcas.update({i: fin_toma + s for i, s in enumerate(INICIO_CIERRE, 14)})
    valores = list(marcas.values())
    if valores != sorted(set(valores)):
        raise ValueError("Las marcas de las 17 escenas deben aumentar estrictamente.")
    return marcas


@dataclass(frozen=True)
class Pista:
    escena: int
    ruta: Path
    inicio: Decimal


def informacion(ruta: Path, tipo: str, *, medir_archivo: bool = False) -> Decimal:
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta el archivo local {ruta}")
    salida = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-show_entries",
            "format=duration:stream=codec_type,duration",
            "-of",
            "json",
            str(ruta.resolve()),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    datos = json.loads(salida.stdout)
    for pista in datos["streams"]:
        if pista["codec_type"] == tipo:
            duracion = pista.get("duration", "N/A")
            if medir_archivo or duracion == "N/A":
                return segundos(datos["format"]["duration"])
            return segundos(duracion)
    raise ValueError(f"{ruta.name} no contiene una pista de {tipo}.")


def preparar_pistas(
    marcas: dict[int, Decimal],
    carpeta: Path,
    duracion: Decimal,
) -> list[Pista]:
    limites = dict(marcas)
    limites[18] = duracion
    pistas = []
    for escena, inicio in marcas.items():
        audio = carpeta / f"escena-{escena:02d}.m4a"
        duracion_audio = informacion(audio, "audio")
        disponible = limites[escena + 1] - inicio
        if disponible <= 0:
            raise ValueError(f"El video termina antes de la escena {escena:02d}.")
        if duracion_audio > disponible:
            print(
                f"Aviso: escena {escena:02d}, narración {duracion_audio:.2f} s, "
                f"escena {disponible:.2f} s. Puede solaparse con la siguiente o cortarse al final.",
                file=sys.stderr,
            )
        pistas.append(Pista(escena, audio, inicio))
    return pistas


def comando_ffmpeg(
    video: Path,
    pistas: list[Pista],
    duracion: Decimal,
    salida: Path,
) -> list[str]:
    args = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostdin", "-y"]
    args += ["-protocol_whitelist", "file", "-i", str(video.resolve())]
    filtros = []
    nombres = []
    for indice, pista in enumerate(pistas, 1):
        args += ["-protocol_whitelist", "file", "-i", str(pista.ruta.resolve())]
        nombre = f"a{indice}"
        retardo = round(pista.inicio * 1000)
        filtros.append(
            f"[{indice}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
            f"asetpts=PTS-STARTPTS,adelay={retardo}:all=1[{nombre}]"
        )
        nombres.append(f"[{nombre}]")
    filtros.append(
        "".join(nombres) + f"amix=inputs={len(pistas)}:normalize=0,"
        "alimiter=limit=0.95:level=0:latency=1,apad[voz]"
    )
    return args + [
        "-filter_complex",
        ";".join(filtros),
        "-map",
        "0:v:0",
        "-map",
        "[voz]",
        "-map_metadata",
        "-1",
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-t",
        str(duracion),
        str(salida.resolve()),
    ]


def montar(video: Path, tiempos: Path, narracion: Path, inicio_toma: Decimal) -> Path:
    marcas = leer_marcas(tiempos, inicio_toma)
    duracion = informacion(video, "video")
    if not 300 <= duracion <= 480:
        raise ValueError(f"El video base dura {duracion:.2f} s. Se requieren de 300 a 480 s.")
    pistas = preparar_pistas(marcas, narracion, duracion)
    SALIDA.mkdir(parents=True, exist_ok=True)
    final = SALIDA / "video-final.mp4"
    if final.exists():
        raise FileExistsError(f"Mueve el archivo existente antes de volver a exportar: {final}")
    with tempfile.TemporaryDirectory(prefix="montaje-", dir=SALIDA) as temporal:
        provisional = Path(temporal) / final.name
        subprocess.run(comando_ffmpeg(video, pistas, duracion, provisional), check=True)
        total = informacion(provisional, "video", medir_archivo=True)
        if not 300 <= total <= 480:
            raise ValueError(f"ffprobe midió {total:.2f} s. Se requieren de 300 a 480 s.")
        # Publica el archivo completo sin pisar el resultado de un montaje concurrente.
        final.hardlink_to(provisional)
    print(f"{final} · {total:.2f} s")
    return final


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--tiempos", type=Path, required=True)
    parser.add_argument("--narracion", type=Path, required=True)
    parser.add_argument(
        "--inicio-toma", default="150", help="segundo del 0 del CSV en el video base"
    )
    args = parser.parse_args(argv)
    try:
        montar(args.video, args.tiempos, args.narracion, segundos(args.inicio_toma))
    except (OSError, ValueError, KeyError, InvalidOperation, subprocess.SubprocessError) as error:
        detalle = getattr(error, "stderr", None)
        print(f"Error: {detalle.strip() if detalle else error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
