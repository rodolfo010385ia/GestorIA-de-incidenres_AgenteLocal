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
# Únicas filas cuya espera (de `segundo_real` a `segundo_visible`) es solo inferencia.
FILAS_ESPERA = ("dictamen", "dictamen_offline")
FUENTE = "/System/Library/Fonts/Supplemental/Arial.ttf"
Espera = tuple[Decimal, Decimal]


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


def leer_esperas(ruta: Path, inicio_toma: Decimal) -> list[Espera]:
    """Devuelve los tramos del video base en los que solo se esperó al modelo."""
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    esperas = []
    for fila in filas:
        if fila["accion"] in FILAS_ESPERA:
            real = segundos(fila["segundo_real"])
            visible = segundos(fila["segundo_visible"])
            if visible - real > 2:
                esperas.append((inicio_toma + real, inicio_toma + visible))
    return esperas


def acortar(instante: Decimal, esperas: list[Espera], factor: Decimal) -> Decimal:
    """Convierte un segundo del video base al segundo del video ya acelerado."""
    acelerado = sum(
        (max(Decimal(0), min(instante, fin) - inicio) for inicio, fin in esperas), Decimal(0)
    )
    return instante - acelerado + acelerado / factor


def filtro_video(esperas: list[Espera], factor: Decimal) -> str:
    """Acelera cada espera y le pone un rótulo con la velocidad y la duración real."""
    tramos: list[tuple[Decimal, Decimal | None, Decimal | None]] = []
    anterior = Decimal(0)
    for inicio, fin in esperas:
        tramos.append((anterior, inicio, None))
        tramos.append((inicio, fin, fin - inicio))
        anterior = fin
    tramos.append((anterior, None, None))
    entradas = "".join(f"[e{i}]" for i in range(len(tramos)))
    filtros = [f"[0:v:0]fps=30,split={len(tramos)}{entradas}"]
    for i, (inicio, fin, real) in enumerate(tramos):
        corte = f"trim=start={inicio}" + ("" if fin is None else f":end={fin}")
        if real is None:
            filtros.append(f"[e{i}]{corte},setpts=PTS-STARTPTS[s{i}]")
            continue
        texto = f"Espera del modelo · {round(real)} s reales · video acelerado {factor:f}x"
        filtros.append(
            f"[e{i}]{corte},setpts=(PTS-STARTPTS)/{factor:f},fps=30,"
            f"drawtext=fontfile={FUENTE}:text='{texto}':fontsize=h/36:fontcolor=white:"
            f"box=1:boxcolor=black@0.8:boxborderw=14:x=(w-text_w)/2:y=h-text_h-h/20[s{i}]"
        )
    salidas = "".join(f"[s{i}]" for i in range(len(tramos)))
    filtros.append(f"{salidas}concat=n={len(tramos)}:v=1:a=0,pad=ceil(iw/2)*2:ceil(ih/2)*2[video]")
    return ";".join(filtros)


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
    esperas: list[Espera] | None = None,
    factor: Decimal = Decimal(1),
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
    if pistas:
        filtros.append(
            "".join(nombres) + f"amix=inputs={len(pistas)}:normalize=0,"
            "alimiter=limit=0.95:level=0:latency=1,apad[voz]"
        )
    if esperas and factor > 1:
        filtros.insert(0, filtro_video(esperas, factor))
        mapa, ajuste = "[video]", []
    else:
        mapa, ajuste = "0:v:0", ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2"]
    if filtros:
        args += ["-filter_complex", ";".join(filtros)]
    args += ["-map", mapa]
    args += ["-map", "[voz]"] if pistas else []
    return args + [
        "-map_metadata",
        "-1",
        *ajuste,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "20",
        *(["-c:a", "aac", "-b:a", "160k"] if pistas else []),
        "-movflags",
        "+faststart",
        "-t",
        str(duracion),
        str(salida.resolve()),
    ]


def montar(
    video: Path,
    tiempos: Path,
    narracion: Path | None,
    inicio_toma: Decimal,
    factor: Decimal = Decimal(1),
) -> Path:
    """Monta el video final; sin narración exporta una vista previa muda."""
    if not 1 <= factor <= 32:
        raise ValueError("--acelerar admite valores de 1 a 32.")
    marcas = leer_marcas(tiempos, inicio_toma)
    original = informacion(video, "video")
    esperas = leer_esperas(tiempos, inicio_toma) if factor > 1 else []
    if factor > 1:
        if not esperas:
            raise ValueError("El CSV no tiene esperas del modelo que acelerar.")
        if esperas[-1][1] > original:
            raise ValueError("El video base termina antes que las esperas del CSV.")
        marcas = {escena: acortar(s, esperas, factor) for escena, s in marcas.items()}
    duracion = acortar(original, esperas, factor).quantize(Decimal("0.001"))
    if narracion is not None and not 300 <= duracion <= 480:
        raise ValueError(
            f"El video quedaría de {duracion:.2f} s. Se requieren de 300 a 480 s; "
            "ajusta --acelerar o el video base."
        )
    pistas = [] if narracion is None else preparar_pistas(marcas, narracion, duracion)
    SALIDA.mkdir(parents=True, exist_ok=True)
    final = SALIDA / ("vista-previa.mp4" if narracion is None else "video-final.mp4")
    if final.exists():
        raise FileExistsError(f"Mueve el archivo existente antes de volver a exportar: {final}")
    with tempfile.TemporaryDirectory(prefix="montaje-", dir=SALIDA) as temporal:
        provisional = Path(temporal) / final.name
        comando = comando_ffmpeg(video, pistas, duracion, provisional, esperas, factor)
        subprocess.run(comando, check=True)
        total = informacion(provisional, "video", medir_archivo=True)
        if narracion is not None and not 300 <= total <= 480:
            raise ValueError(f"ffprobe midió {total:.2f} s. Se requieren de 300 a 480 s.")
        # Publica el archivo completo sin pisar el resultado de un montaje concurrente.
        final.hardlink_to(provisional)
    for escena, inicio in marcas.items():
        minutos, resto = divmod(float(inicio), 60)
        print(f"Escena {escena:02d} en {int(minutos)}:{resto:04.1f}")
    print(f"{final} · {total:.2f} s")
    return final


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--tiempos", type=Path, required=True)
    voz = parser.add_mutually_exclusive_group(required=True)
    voz.add_argument("--narracion", type=Path)
    voz.add_argument("--vista-previa", action="store_true", help="video mudo para narrar encima")
    parser.add_argument(
        "--inicio-toma", default="150", help="segundo del 0 del CSV en el video base"
    )
    parser.add_argument(
        "--acelerar", default="1", help="velocidad de las esperas del modelo (1 = sin cambios)"
    )
    args = parser.parse_args(argv)
    try:
        montar(
            args.video,
            args.tiempos,
            args.narracion,
            segundos(args.inicio_toma),
            segundos(args.acelerar),
        )
    except (OSError, ValueError, KeyError, InvalidOperation, subprocess.SubprocessError) as error:
        detalle = getattr(error, "stderr", None)
        print(f"Error: {detalle.strip() if detalle else error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
