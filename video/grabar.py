"""Orquesta la toma que QuickTime graba en la Mac."""

from __future__ import annotations

import argparse
import csv
import fcntl
import json
import math
import os
import re
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext, Locator, Page

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "video/salida"
ZIP = "gestor-ia-incidentes-v1.0.1.zip"
PROYECTO = "gestor-ia-incidentes"
MODELO = "qwen3-4b"
IMAGEN = "openvino/model_server:2026.5.0"
TABLERO = "http://127.0.0.1:8501"
RESOLUCION = "1920 x 1080"
ESPERA_MODELO_S = 600
# El navegador ocupa la pantalla con este zoom para que el texto se lea en el video.
ZOOM = 1.4
# Playwright no mueve el puntero del sistema: se dibuja uno dentro de la página.
PUNTERO = """
(() => {
  const crear = (id, estilo) => {
    let nodo = document.getElementById(id);
    if (!nodo) {
      nodo = document.createElement('div');
      nodo.id = id;
      Object.assign(nodo.style, {position: 'fixed', zIndex: 2147483647,
        pointerEvents: 'none', borderRadius: '50%'}, estilo);
      document.documentElement.appendChild(nodo);
    }
    return nodo;
  };
  document.addEventListener('mousemove', e => {
    const punto = crear('puntero-demo', {width: '22px', height: '22px',
      border: '3px solid #111827', background: '#facc15'});
    punto.style.left = (e.clientX - 14) + 'px';
    punto.style.top = (e.clientY - 14) + 'px';
  }, true);
  document.addEventListener('mousedown', e => {
    const onda = crear('onda-demo', {width: '90px', height: '90px',
      border: '6px solid #facc15', background: 'rgba(250, 204, 21, 0.3)'});
    onda.style.left = (e.clientX - 51) + 'px';
    onda.style.top = (e.clientY - 51) + 'px';
    onda.style.display = 'block';
    setTimeout(() => { onda.style.display = 'none'; }, 900);
  }, true);
})();
"""
IDS = (
    "listar",
    "instalar",
    "ovms",
    "readme",
    "datos",
    "memoria",
    "tablero",
    "abrir",
    "siguiente",
    "herramientas",
    "cpu",
    "detalle",
    "dictamen",
    "aprobar",
    "salida",
    "sin_wifi",
    "repetir_datos",
    "repetir",
    "puertos",
    "guardia",
    "auditoria",
    "resultados",
    "reproducibilidad",
    "cita",
    "componentes",
    "volver",
    "dictamen_offline",
    "fin",
)


class Accion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    segundo: int = Field(ge=0, strict=True)
    escena: int = Field(ge=7, le=13, strict=True)
    tipo: Literal["terminal", "navegador", "red", "espera"]
    detalle: str
    narracion: int


def cargar_acciones(ruta: Path = RAIZ / "video/acciones.yaml") -> list[Accion]:
    acciones = [Accion.model_validate(fila) for fila in yaml.safe_load(ruta.read_text())]
    segundos = [a.segundo for a in acciones]
    escenas = [a.escena for a in acciones]
    if (
        len(acciones) != len(IDS)
        or segundos[0] != 0
        or segundos != sorted(set(segundos))
        or list(dict.fromkeys(escenas)) != list(range(7, 14))
        or escenas != sorted(escenas)
        or any(a.narracion != a.escena for a in acciones)
    ):
        raise ValueError(
            "La línea de tiempo debe conservar las acciones y escenas 7 a 13 en orden."
        )
    return acciones


def ejecutar_tiempos(
    acciones: list[Accion],
    actuar: Callable[[str, Accion], str],
    salida: Path,
    *,
    ensayo: bool,
    desde: int = 7,
    reloj: Callable[[], float] = time.monotonic,
    dormir: Callable[[float], None] = time.sleep,
    preparar: Callable[[str], None] = lambda _: None,
    cuenta_regresiva: Callable[[], None] | None = None,
) -> None:
    """Ejecuta el contexto previo sin pausas y conserva el desfase que se acumula."""
    pares = list(zip(IDS, acciones, strict=True))
    for clave, accion in pares:
        if accion.escena < desde:
            preparar(clave)
            actuar(clave, accion)
    base = next(a.segundo for a in acciones if a.escena == desde)
    if cuenta_regresiva is None:
        for segundos in range(5, 0, -1):
            print(f"{segundos}…", flush=True)
            dormir(1)
    else:
        cuenta_regresiva()
    cero = reloj()
    campos = (
        "modo",
        "accion",
        "escena",
        "segundo_guion",
        "segundo_planeado",
        "segundo_real",
        "segundo_visible",
        "segundo_fin",
        "desfase",
        "inicio",
        "fin",
        "estado",
        "nota",
    )
    with salida.open("x", encoding="utf-8", newline="") as archivo:
        csv_log = csv.DictWriter(archivo, fieldnames=campos)
        csv_log.writeheader()
        retraso = 0.0
        for indice, (clave, accion) in enumerate(pares):
            if accion.escena < desde:
                continue
            planeado = accion.segundo - base
            objetivo = cero + planeado + retraso
            dormir(max(0, objetivo - reloj()))
            inicio = datetime.now().astimezone().isoformat(timespec="milliseconds")
            real = reloj() - cero
            visible = real
            estado, nota = "ok", ""
            try:
                preparar(clave)
                visible = reloj() - cero
                nota = actuar(clave, accion)
            except BaseException as error:
                estado, nota = "error", type(error).__name__
                raise
            finally:
                fin = reloj() - cero
                desfase = visible - planeado
                csv_log.writerow(
                    dict(
                        modo="ensayo" if ensayo else "grabar",
                        accion=clave,
                        escena=accion.escena,
                        segundo_guion=accion.segundo,
                        segundo_planeado=planeado,
                        segundo_real=f"{real:.3f}",
                        segundo_visible=f"{visible:.3f}",
                        segundo_fin=f"{fin:.3f}",
                        desfase=f"{desfase:.3f}",
                        inicio=inicio,
                        fin=datetime.now().astimezone().isoformat(timespec="milliseconds"),
                        estado=estado,
                        nota=nota,
                    )
                )
                archivo.flush()
                print(
                    f"E{accion.escena:02d} {clave:18} {planeado:>6.1f} → {visible:>7.3f} "
                    f"({desfase:+.3f} s) {estado} {nota}",
                    flush=True,
                )
            # Tras una espera larga, el resto de la toma conserva su espacio visual.
            retraso = max(retraso, visible - planeado)
            if indice + 1 < len(acciones):
                siguiente = acciones[indice + 1].segundo - base
                retraso = max(retraso, fin - siguiente)


def comando(
    *args: str, limite: float = 8, comprobar: bool = True
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        text=True,
        capture_output=True,
        timeout=limite,
        check=comprobar,
        cwd=RAIZ,
    )


def esperar(condicion: Callable[[], bool], limite: float, mensaje: str) -> None:
    hasta = time.monotonic() + limite
    while not condicion():
        if time.monotonic() >= hasta:
            raise RuntimeError(mensaje)
        time.sleep(0.1)


def interfaz_wifi() -> str:
    puertos = comando("/usr/sbin/networksetup", "-listallhardwareports").stdout
    interfaz = re.search(r"Hardware Port: (?:Wi-Fi|AirPort)\nDevice: (en\d+)", puertos)
    if interfaz is None:
        raise RuntimeError("No se encontró la interfaz Wi-Fi.")
    return interfaz[1]


def hay_ruta_ipv4() -> bool:
    # En macOS `route get` termina con código 0 aunque responda «not in table».
    salida = comando("/sbin/route", "-n", "get", "1.1.1.1", comprobar=False).stdout
    return "interface:" in salida


class Wifi:
    def __init__(self, ensayo: bool) -> None:
        self.ensayo = ensayo
        self.interfaz = ""
        self.modificado = False
        self.prefijo = ("/usr/sbin/networksetup",)

    def encendido(self) -> bool:
        salida = comando("/usr/sbin/networksetup", "-getairportpower", self.interfaz).stdout.strip()
        if salida.endswith(": On"):
            return True
        if salida.endswith(": Off"):
            return False
        raise RuntimeError(f"No se pudo determinar el estado del Wi-Fi en {self.interfaz}.")

    def preparar(self) -> None:
        self.interfaz = interfaz_wifi()
        if not self.encendido():
            raise RuntimeError("Enciende el Wi-Fi antes de empezar.")
        # Verifica exactamente la misma operación que usará la restauración.
        for prefijo in (self.prefijo, ("/usr/bin/sudo", "-n", "/usr/sbin/networksetup")):
            resultado = comando(*prefijo, "-setairportpower", self.interfaz, "on", comprobar=False)
            if resultado.returncode == 0 and self.encendido():
                self.prefijo = prefijo
                return
        raise RuntimeError("networksetup requiere autorización. Consulta video/README.md.")

    def apagar(self) -> str:
        if self.ensayo:
            return "simulado: Wi-Fi sigue encendido"
        if not self.encendido():
            raise RuntimeError("El Wi-Fi cambió desde la verificación inicial.")
        self.modificado = True
        comando(*self.prefijo, "-setairportpower", self.interfaz, "off")
        esperar(lambda: not self.encendido(), 5, "El Wi-Fi sigue encendido.")
        esperar(
            lambda: not hay_ruta_ipv4(),
            10,
            "Sigue habiendo ruta IPv4. Revisa Ethernet, VPN o tethering.",
        )
        return f"Wi-Fi apagado ({self.interfaz})"

    def restaurar(self) -> None:
        if not self.modificado:
            return
        error = None
        for _ in range(3):
            try:
                comando(*self.prefijo, "-setairportpower", self.interfaz, "on")
                esperar(self.encendido, 5, "El Wi-Fi sigue apagado.")
                self.modificado = False
                print(f"Wi-Fi encendido y verificado ({self.interfaz}).", flush=True)
                return
            except (RuntimeError, OSError, subprocess.SubprocessError) as fallo:
                error = fallo
        raise RuntimeError(
            f"Enciende el Wi-Fi desde el menú de macOS ({self.interfaz})."
        ) from error


def _interrumpir(senal: int, _frame: object) -> None:
    raise KeyboardInterrupt(signal.Signals(senal).name)


@contextmanager
def proteger_wifi(wifi: Wifi) -> Iterator[None]:
    senales = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
    anteriores = {senal: signal.signal(senal, _interrumpir) for senal in senales}
    try:
        yield
    finally:
        try:
            for senal in senales:
                signal.signal(senal, signal.SIG_IGN)
            wifi.restaurar()
        finally:
            for senal, anterior in anteriores.items():
                signal.signal(senal, anterior)


def osascript(programa: str, *args: str) -> str:
    return comando("/usr/bin/osascript", "-e", programa, *args, limite=15).stdout.strip()


ABRIR_TERMINALES = """
on run argv
    tell application "Terminal"
        activate
        set primera to do script (item 1 of argv)
        set tty1 to tty of primera
        set izquierda to 0
        repeat with ventana in windows
            repeat with ficha in tabs of ventana
                if tty of ficha is tty1 then set izquierda to id of ventana
            end repeat
        end repeat
        if izquierda is 0 then error "No se encontró la pestaña 1"
        set index of window id izquierda to 1
        set frontmost of window id izquierda to true
    end tell
    tell application "System Events"
        tell process "Terminal"
            set frontmost to true
            delay 0.3
            keystroke "t" using {command down}
        end tell
    end tell
    tell application "Terminal"
        repeat 30 times
            if (count tabs of window id izquierda) is 2 then exit repeat
            delay 0.1
        end repeat
        if (count tabs of window id izquierda) is 2 then
            set segunda to tab 2 of window id izquierda
            do script (item 1 of argv) in segunda
        else
            set segunda to do script (item 1 of argv)
        end if
        set tty2 to tty of segunda
        if tty1 is tty2 then error "La segunda terminal no obtuvo su dispositivo"
        set tercera to do script (item 2 of argv)
        set tty3 to tty of tercera
        set medio to 0
        set derecha to 0
        repeat with ventana in windows
            repeat with ficha in tabs of ventana
                if tty of ficha is tty2 then set medio to id of ventana
                if tty of ficha is tty3 then set derecha to id of ventana
            end repeat
        end repeat
        if medio is 0 or derecha is 0 or derecha is medio or derecha is izquierda then
            error "No se encontraron las terminales de la demo"
        end if
        set bounds of window id derecha to {1290, 610, 1920, 1035}
        if medio is not izquierda then set bounds of window id medio to {0, 45, 1280, 1035}
        set bounds of window id izquierda to {0, 45, 1280, 1035}
        set primeras to (izquierda as text) & "," & tty1 & "," & medio & "," & tty2
        return primeras & "," & derecha & "," & tty3
    end tell
end run
"""

EN_TERMINAL = """
on run argv
    set ventana to (item 1 of argv) as integer
    set dispositivo to item 2 of argv
    set orden to item 3 of argv
    tell application "Terminal"
        activate
        set index of window id ventana to 1
        set frontmost of window id ventana to true
        repeat with ficha in tabs of window id ventana
            if tty of ficha is dispositivo then
                set selected tab of window id ventana to ficha
                if orden is "INTERRUMPIR" then
                    tell application "System Events" to keystroke "c" using control down
                else if orden is not "" then
                    do script orden in ficha
                end if
                return
            end if
        end repeat
    end tell
    error "No se encontró la pestaña de la toma"
end run
"""


class Terminal:
    def __init__(self, carpeta: Path, ruedas: Path, marcas: Path, docker: str) -> None:
        entorno = (
            f"export REPO={shlex.quote(str(RAIZ))} DOCKER_HOST={shlex.quote(docker)} "
            f"VIDEO_MARCAS={shlex.quote(str(marcas))} "
            f"PIP_NO_INDEX=1 PIP_FIND_LINKS={shlex.quote(ruedas.as_uri())} "
            "PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_COMPILE=0 "
            "PIP_EXTRA_INDEX_URL= PIP_INDEX_URL=; unset DOCKER_CONTEXT; "
            "unset DB_RUTA AUDITORIA_RUTA OVMS_URL MODELO; "
            """if [ -n "${ZSH_VERSION:-}" ]; then PROMPT='%1~ %# '; """
            """elif [ -n "${BASH_VERSION:-}" ]; then PS1='\\W \\$ '; fi; clear"""
        )
        inicio = f"cd {shlex.quote(str(carpeta))} && {entorno}"
        datos = osascript(ABRIR_TERMINALES, inicio, entorno).split(",")
        izquierda, uno, medio, dos, derecha, tres = datos
        if medio != izquierda:
            print("Terminal abrió la segunda pestaña como una ventana independiente.", flush=True)
        self.pestanas = {1: (izquierda, uno), 2: (medio, dos), 3: (derecha, tres)}
        self.marcas = marcas
        self.jobs: dict[int, Path] = {}
        self.secuencia = 0

    def mostrar(self, pestana: int, orden: str = "") -> None:
        osascript(EN_TERMINAL, *self.pestanas[pestana], orden)

    def lanzar(self, pestana: int, orden: str) -> Path:
        anterior = self.jobs.get(pestana)
        if anterior is not None:
            self.esperar(anterior)
        self.secuencia += 1
        marca = self.marcas / f"{self.secuencia}.rc"
        self.jobs[pestana] = marca
        guardar = f"printf '%s\\n' $? > \"$VIDEO_MARCAS/{marca.name}\""
        self.mostrar(pestana, f"{{ {orden}; }}; {guardar}")
        return marca

    def cuenta_regresiva(self) -> None:
        print("Cuenta regresiva de 5 segundos en la pestaña 1.", flush=True)
        orden = "for s in 5 4 3 2 1; do printf '%s…\\n' \"$s\"; sleep 1; done"
        self.esperar(self.lanzar(1, orden), 12)

    @staticmethod
    def esperar(marca: Path, limite: float = 150) -> None:
        def resultado() -> bool:
            if not marca.exists():
                return False
            codigo = marca.read_text().strip()
            if codigo and codigo != "0":
                raise RuntimeError(
                    f"Un comando visible terminó con código {codigo}. Revisa Terminal."
                )
            return codigo == "0"

        esperar(resultado, limite, "Terminal no confirmó que el comando terminara.")

    def cancelar_trabajos(self) -> None:
        for pestana, marca in self.jobs.items():
            if not marca.exists():
                try:
                    self.mostrar(pestana, "INTERRUMPIR")
                except (OSError, subprocess.SubprocessError):
                    print(
                        f"Detén el comando de la pestaña de demo {pestana} con Ctrl+C.",
                        file=sys.stderr,
                    )


def url_local(url: str) -> bool:
    destino = urlsplit(url)
    return (
        destino.scheme == "http" or destino.scheme == "ws"
    ) and destino.netloc == "127.0.0.1:8501"


def tamano_pantalla() -> tuple[int, int]:
    """Ancho y alto en puntos de la pantalla principal."""
    salida = comando(
        "/usr/bin/osascript",
        "-l",
        "JavaScript",
        "-e",
        "ObjC.import('AppKit'); const f = $.NSScreen.screens.js[0].frame; "
        "f.size.width + 'x' + f.size.height",
    ).stdout.strip()
    ancho, alto = salida.split("x")
    return int(ancho), int(alto)


def abrir_navegador(pila: ExitStack) -> BrowserContext:
    from playwright.sync_api import sync_playwright

    chromium = pila.enter_context(sync_playwright()).chromium
    ancho, alto = tamano_pantalla()
    # El zoom solo se puede fijar en las preferencias de un perfil; este es desechable.
    perfil = Path(pila.enter_context(tempfile.TemporaryDirectory(prefix="perfil-", dir=SALIDA)))
    (perfil / "Default").mkdir()
    (perfil / "Default/Preferences").write_text(
        json.dumps({"partition": {"default_zoom_level": {"x": math.log(ZOOM) / math.log(1.2)}}})
    )
    contexto = chromium.launch_persistent_context(
        perfil,
        headless=False,
        no_viewport=True,
        service_workers="block",
        args=[
            f"--window-size={ancho},{alto - 45}",
            "--window-position=0,45",
            "--disable-background-networking",
            "--no-proxy-server",
            "--disable-component-update",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
        ],
    )
    pila.callback(contexto.close)
    contexto.navegador_demo = chromium.executable_path
    contexto.set_default_timeout(8000)
    contexto.add_init_script(PUNTERO)
    contexto.route("**/*", lambda r: r.continue_() if url_local(r.request.url) else r.abort())
    contexto.route_web_socket(
        "**/*", lambda r: r.connect_to_server() if url_local(r.url) else r.close()
    )
    return contexto


def traer_navegador(ruta: str) -> None:
    """Pone el navegador de la demo por encima de las terminales."""
    aplicacion = ruta.split("/Contents/MacOS/")[0]
    osascript("on run argv\ntell application (item 1 of argv) to activate\nend run", aplicacion)


def abrir_documento(contexto: BrowserContext, ruta: Path) -> Page:
    from markdown_it import MarkdownIt

    motor = MarkdownIt("commonmark", {"html": False}).enable("table")
    pagina = contexto.new_page()
    pagina.set_content(
        "<meta charset='utf-8'>"
        "<meta http-equiv='Content-Security-Policy' "
        "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        f"<title>{ruta.stem}</title>"
        "<style>body{font:20px system-ui;margin:2rem auto;max-width:1100px;padding:0 1rem}"
        "table{border-collapse:collapse}td,th{border:1px solid #b7bec7;padding:.5rem}"
        "pre{white-space:pre-wrap;background:#edf1f5;padding:1rem}</style>"
        + motor.render(ruta.read_text()),
    )
    return pagina


def docker_local() -> str:
    contexto = os.environ.get("DOCKER_CONTEXT")
    endpoint = os.environ.get("DOCKER_HOST") if not contexto else None
    if not endpoint:
        endpoint = comando(
            "docker",
            "context",
            "inspect",
            contexto or comando("docker", "context", "show").stdout.strip(),
            "--format",
            "{{.Endpoints.docker.Host}}",
        ).stdout.strip()
    if not endpoint.startswith("unix:///"):
        raise RuntimeError("Selecciona un contexto local de Docker Desktop (socket Unix).")
    return endpoint


def puerto_libre(*puertos: str) -> bool:
    resultado = comando(
        "lsof",
        "-nP",
        *(f"-iTCP:{puerto}" for puerto in puertos),
        "-sTCP:LISTEN",
        comprobar=False,
    )
    if resultado.returncode not in (0, 1) or resultado.stderr:
        raise RuntimeError("lsof no pudo comprobar los puertos 8000 y 8501.")
    return resultado.returncode == 1


def base_limpia() -> bool:
    if not (RAIZ / "estado.db").is_file():
        return False
    with closing(sqlite3.connect((RAIZ / "estado.db").as_uri() + "?mode=ro", uri=True)) as con:
        estados = con.execute("SELECT id, estado FROM incidentes ORDER BY id").fetchall()
        dictamenes = con.execute("SELECT COUNT(*) FROM dictamenes").fetchone()[0]
    audit = RAIZ / "logs/audit.jsonl"
    return (
        len(estados) == 14
        and estados[0][0] == "INC-101"
        and all(estado == "Nuevo" for _, estado in estados)
        and not dictamenes
        and (not audit.exists() or audit.stat().st_size == 0)
        and not (RAIZ / "salidas/INC-101.json").exists()
    )


def confirmar(pregunta: str) -> bool:
    if not sys.stdin.isatty():
        return False
    return input(f"{pregunta} [s/N] ").strip().casefold() in {"s", "sí", "si"}


def reiniciar() -> None:
    if not confirmar(
        "¿Recrear estado.db y borrar audit.jsonl y las salidas de los casos sintéticos?"
    ):
        print("Reinicio cancelado.")
        return
    if not puerto_libre("8501"):
        raise RuntimeError("Detén el tablero de demo antes de reiniciar.")
    directorios = (RAIZ / "logs", RAIZ / "salidas")
    if any(ruta.is_symlink() for ruta in directorios):
        raise RuntimeError("Quita los enlaces de los directorios locales logs/ y salidas/.")
    # El mismo candado que toma app/modos.py mientras hay inferencias.
    with (RAIZ / "estado.db-modos.lock").open("ab") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Hay un modo del agente en ejecución.") from error
        with tempfile.TemporaryDirectory(prefix="reinicio-", dir=SALIDA) as temporal:
            nueva = Path(temporal) / "estado.db"
            resultado = comando(
                sys.executable,
                "scripts/cargar_datos.py",
                "--ruta",
                str(nueva),
                limite=45,
            )
            for sufijo in ("-wal", "-shm"):
                (RAIZ / f"estado.db{sufijo}").unlink(missing_ok=True)
            nueva.replace(RAIZ / "estado.db")
        (RAIZ / "logs/audit.jsonl").unlink(missing_ok=True)
        for incidente in (RAIZ / "datos/incidentes").glob("INC-*.json"):
            (RAIZ / "salidas" / incidente.name).unlink(missing_ok=True)
    print(resultado.stdout.replace(str(nueva), "estado.db").strip())


def permisos_terminal() -> bool:
    ventanas = osascript(
        'tell application "Terminal" to get name\n'
        'tell application "System Events" to tell process "Terminal" to count windows'
    )
    return ventanas.isdecimal()


def chromium_instalado() -> bool:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        return Path(playwright.chromium.executable_path).is_file()


def verificar(args: argparse.Namespace, wifi: Wifi, *, grabacion: bool) -> bool:
    def comprobar(nombre: str, condicion: Callable[[], bool], ayuda: str) -> bool:
        try:
            ok = condicion()
        except (
            ValueError,
            RuntimeError,
            OSError,
            sqlite3.Error,
            ImportError,
            subprocess.SubprocessError,
        ):
            ok = False
        print(f"{'✓' if ok else '✗'} {nombre}" + ("" if ok else f" · {ayuda}"), flush=True)
        return ok

    def comprobar_python() -> bool:
        from importlib.metadata import version

        return (
            sys.version_info[:2] == (3, 12)
            and Path(sys.prefix) == RAIZ / ".venv"
            and version("playwright") == "1.57.0"
            and version("markdown-it-py") == "4.0.0"
            and shutil.which("python3.12") is not None
        )

    def permiso_red() -> bool:
        wifi.preparar()
        return True

    requisitos = [
        (
            "Python 3.12, .venv y dependencias de video",
            comprobar_python,
            "Activa .venv e instala video/requirements-video.txt.",
        ),
        (
            "Chromium local de Playwright",
            chromium_instalado,
            "Ejecuta python -m playwright install chromium.",
        ),
        (
            "Docker Desktop local",
            lambda: bool(
                comando(
                    "docker",
                    "--host",
                    docker_local(),
                    "info",
                    "--format",
                    "{{.ServerVersion}}",
                ).stdout.strip()
            ),
            "Abre Docker Desktop y usa su contexto local.",
        ),
        (
            "Imagen OVMS y modelo convertido",
            lambda: (
                comando("docker", "--host", docker_local(), "image", "inspect", IMAGEN).returncode
                == 0
                and (RAIZ / "modelos/qwen3-4b-int4-ov/openvino_model.bin").stat().st_size > 0
                and (RAIZ / "modelos/qwen3-4b-int4-ov/openvino_model.xml").is_file()
            ),
            "Prepara la imagen y el modelo según el README principal.",
        ),
        (
            "Puertos 8000 y 8501 libres",
            lambda: puerto_libre("8000", "8501"),
            "Identifica las escuchas con lsof y detén los servicios de demo.",
        ),
        ("Base de demo reiniciada", base_limpia, "Ejecuta grabar.py reiniciar y confirma."),
        (
            "Mac conectada a la corriente",
            lambda: "'AC Power'" in comando("pmset", "-g", "batt").stdout,
            "Conecta el adaptador de corriente.",
        ),
        (
            "No molestar, perfil Terminal de 18–20 pt y Monitor de Actividad preparado",
            lambda: (
                args.confirmar_escritorio
                or confirmar(
                    "¿No molestar activo, apps ajenas cerradas, letra de Terminal 18–20 pt "
                    "y Monitor de Actividad en CPU?"
                )
            ),
            "Prepara el escritorio y confírmalo.",
        ),
        (
            f"Resolución fija {args.resolucion}",
            lambda: (
                args.resolucion
                in comando(
                    "system_profiler",
                    "SPDisplaysDataType",
                ).stdout
            ),
            "Revisa Ajustes > Pantallas y system_profiler SPDisplaysDataType.",
        ),
        (
            "QuickTime grabando pantalla completa",
            lambda: (
                not grabacion
                or args.confirmar_quicktime
                or confirmar("¿QuickTime ya graba la pantalla completa?")
            ),
            "Inicia la captura y confirma antes de la cuenta regresiva.",
        ),
        (
            "Automatización y Accesibilidad de Terminal",
            permisos_terminal,
            "Permite a Terminal controlar System Events en Automatización "
            "y activa Terminal en Accesibilidad.",
        ),
        (
            "Wi-Fi encendido",
            lambda: setattr(wifi, "interfaz", interfaz_wifi()) or wifi.encendido(),
            "Enciende el Wi-Fi.",
        ),
        (
            "ZIP, SHA-256, carpeta limpia y paquetes de pip locales",
            lambda: (
                (args.carpeta_demo / ZIP).is_file()
                and (args.carpeta_demo / f"{ZIP}.sha256").is_file()
                and not (args.carpeta_demo / PROYECTO).exists()
                and not (args.carpeta_demo / PROYECTO).is_symlink()
                and any(args.ruedas.glob("*.whl"))
            ),
            "Prepara la carpeta y las ruedas como indica video/README.md.",
        ),
    ]
    if grabacion:
        requisitos.insert(
            11,
            (
                "Permiso Wi-Fi para cambiar el estado sin diálogo",
                permiso_red,
                "Prueba networksetup antes de grabar. Consulta video/README.md.",
            ),
        )
    else:
        requisitos.pop(9)
    resultados = [comprobar(*fila) for fila in requisitos]
    return all(resultados)


class Toma:
    navegador = ""
    puntero = (40.0, 40.0)

    def __init__(self, term: Terminal, contexto: BrowserContext, wifi: Wifi, carpeta: Path) -> None:
        self.navegador = contexto.navegador_demo
        self.term = term
        self.wifi = wifi
        self.proyecto = carpeta / PROYECTO
        self.readme = abrir_documento(contexto, RAIZ / "README.md")
        self.resultados = abrir_documento(contexto, RAIZ / "docs/RESULTADOS.md")
        self.tablero = contexto.new_page()
        # El perfil nuevo abre una pestaña vacía que no forma parte de la demo.
        for pagina in contexto.pages:
            if pagina not in (self.readme, self.resultados, self.tablero):
                pagina.close()
        self.instalacion: Path | None = None
        self.ovms: Path | None = None

    def _frente(self, pagina: Page) -> None:
        pagina.bring_to_front()
        if self.navegador:
            traer_navegador(self.navegador)

    def _senalar(self, localizador: Locator) -> None:
        """Lleva el puntero dibujado hasta el elemento, a una velocidad que se pueda seguir."""
        localizador.scroll_into_view_if_needed()
        caja = localizador.bounding_box()
        if caja is None:
            return
        pagina = localizador.page
        x0, y0 = self.puntero
        x1, y1 = caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2
        # Playwright no espera entre pasos: se reparte el recorrido para que se vea.
        for paso in range(1, 26):
            pagina.mouse.move(x0 + (x1 - x0) * paso / 25, y0 + (y1 - y0) * paso / 25)
            pagina.wait_for_timeout(25)
        self.puntero = (x1, y1)
        pagina.wait_for_timeout(500)

    def _destacar(self, pagina: Page, *localizadores: Locator) -> None:
        self._frente(pagina)
        if localizadores:
            self._senalar(localizadores[0])
        for localizador in localizadores:
            localizador.scroll_into_view_if_needed()
            localizador.evaluate(
                """elemento => {
                    elemento.style.outline = '5px solid #facc15';
                    setTimeout(() => elemento.style.removeProperty('outline'), 3000);
                }"""
            )

    def _texto(self, texto: str) -> Locator:
        return self.tablero.get_by_text(texto, exact=True).first

    def _resultado(self) -> None:
        from playwright.sync_api import TimeoutError as TiempoAgotado

        self._frente(self.tablero)
        try:
            self._texto("Evidencia citada: línea 62 del log").wait_for(
                timeout=ESPERA_MODELO_S * 1000
            )
        except TiempoAgotado as error:
            raise RuntimeError(
                f"INC-101 no mostró el dictamen con la línea 62 en {ESPERA_MODELO_S} s."
            ) from error

    def _revision(self) -> Locator:
        return self.tablero.locator(".st-key-aprobar_INC-101").get_by_role("button", name="Aprobar")

    def _aprobar(self) -> None:
        self._frente(self.tablero)
        salida = self.proyecto / "salidas/INC-101.json"
        boton = self._revision()
        self._senalar(boton)
        boton.click()
        # Streamlit puede reemplazar el botón al completar el último rerun del agente.
        # Reintenta solo si la tarjeta sigue pendiente y la salida todavía no existe.
        try:
            esperar(salida.is_file, 2, "La aprobación aún no se refleja en disco.")
        except RuntimeError:
            if boton.is_visible() and boton.is_enabled():
                boton.click()
            esperar(salida.is_file, 15, "No se exportó INC-101.")

    def _actuar_terminal(self, clave: str, accion: Accion) -> str:
        bloques = re.findall(r"`([^`]+)`", accion.detalle)
        # La fila de instalación cita después del comando su salida esperada.
        literal = bloques[0] if clave == "instalar" else bloques[-1]
        if clave == "instalar":
            self.instalacion = self.term.lanzar(1, literal)
        elif clave == "ovms":
            esperar(
                (self.proyecto / "scripts/iniciar_ovms.sh").is_file,
                45,
                "Falta iniciar_ovms.sh en el paquete descomprimido.",
            )
            self.ovms = self.term.lanzar(2, literal)
        elif clave == "memoria":
            self.term.lanzar(3, literal)
        elif clave == "tablero":
            self.term.lanzar(1, literal)
        else:
            pestana = 1 if clave == "listar" else 2
            self.term.esperar(self.term.lanzar(pestana, literal), 20)
        return ""

    def _repetir_datos(self, accion: Accion) -> str:
        self.tablero.goto("about:blank")
        literal = re.search(r"`([^`]+)`", accion.detalle)[1]
        ping, carga = literal.split("; ", 1)
        if self.wifi.ensayo:
            orden = f"printf '%s\\n' {shlex.quote('Ensayo: se omite ' + ping)}; {carga}"
        else:
            orden = f"if {ping}; then false; else {carga}; fi"
        self.term.esperar(self.term.lanzar(2, orden), 20)
        return "ping simulado" if self.wifi.ensayo else "sin ruta IPv4 y ping fallido"

    def preparar(self, clave: str) -> None:
        if clave in {"memoria", "tablero"}:
            if self.instalacion is None or self.ovms is None:
                raise RuntimeError("Faltan los procesos de instalación u OVMS.")
            self.term.esperar(self.instalacion)
            self.term.esperar(self.ovms)
        elif clave in {"dictamen", "dictamen_offline"}:
            self._resultado()

    def actuar(self, clave: str, accion: Accion) -> str:
        if clave == "datos":
            self.term.mostrar(1)
            return "instalación en paralelo hasta la escena 8"
        if clave == "sin_wifi":
            self.term.mostrar(2)
            mensaje = self.wifi.apagar()
            orden = f"networksetup -setairportpower {self.wifi.interfaz} off · {mensaje}"
            self.term.esperar(self.term.lanzar(2, f"printf '%s\\n' {shlex.quote(orden)}"), 8)
            return mensaje
        if clave == "repetir_datos":
            return self._repetir_datos(accion)
        if accion.tipo == "terminal":
            return self._actuar_terminal(clave, accion)
        if clave == "readme":
            self._destacar(
                self.readme,
                self.readme.get_by_role("heading", name=re.compile("5. Descargar OVMS")),
            )
        elif clave == "abrir":
            esperar(
                lambda: (
                    comando(
                        "curl",
                        "-q",
                        "--noproxy",
                        "*",
                        "-fsS",
                        "--max-time",
                        "1",
                        f"{TABLERO}/_stcore/health",
                        comprobar=False,
                    ).stdout.strip()
                    == "ok"
                ),
                30,
                "No respondió el tablero local.",
            )
            self.tablero.goto(TABLERO)
            self._destacar(
                self.tablero,
                *map(
                    self._texto,
                    ("¿Dónde corre el modelo?", "Lo que ve OpenVINO", "La máquina"),
                ),
            )
        elif clave in {"siguiente", "repetir"}:
            self._frente(self.tablero)
            if clave == "repetir":
                self.tablero.goto(TABLERO)
            # El tablero expone «Siguiente» únicamente en el modo por pasos.
            boton = self.tablero.get_by_role("button", name="Siguiente", exact=True)
            self._senalar(boton)
            boton.click()
        elif clave in {"herramientas", "detalle"}:
            self._destacar(self.tablero, self._texto("Detalle del incidente"))
            return "inferencia en paralelo hasta el dictamen"
        elif clave == "cpu":
            self.term.mostrar(3)
            osascript('tell application "Activity Monitor" to activate')
            return "inferencia en paralelo con Monitor de Actividad y docker stats"
        elif clave == "dictamen":
            self._destacar(
                self.tablero,
                self._texto("Última respuesta"),
                self._texto("Diagnóstico"),
                self._texto("Acción propuesta"),
            )
            return "fin de la espera del modelo con Wi-Fi"
        elif clave == "aprobar":
            self._aprobar()
        elif clave in {"resultados", "reproducibilidad", "cita", "componentes"}:
            selectores = {
                "resultados": self.resultados.get_by_role(
                    "heading", name="Tabla de pruebas", exact=True
                ),
                "reproducibilidad": self.resultados.get_by_role(
                    "row", name=re.compile("^Reproducibilidad")
                ),
                "cita": self.resultados.get_by_role(
                    "heading", name="Caso fallido y ajuste de cita"
                ),
                "componentes": self.resultados.get_by_text(
                    "8 de 12 componentes locales", exact=False
                ),
            }
            self._destacar(self.resultados, selectores[clave].first)
        elif clave == "volver":
            self._frente(self.tablero)
            return "inferencia en paralelo hasta el dictamen sin red"
        elif clave == "dictamen_offline":
            self._revision().wait_for()
            self._destacar(
                self.tablero,
                self._texto("Evidencia citada: línea 62 del log"),
                self._texto("(Requiere intervención)"),
            )
            return (
                "fin de la espera del modelo sin Wi-Fi"
                if not self.wifi.ensayo
                else "fin de inferencia (Wi-Fi simulado)"
            )
        elif clave != "fin":
            raise ValueError(f"Acción desconocida: {clave}")
        return ""


def detener_ovms(endpoint: str, proyecto: Path) -> None:
    docker = ("docker", "--host", endpoint)
    inspeccion = comando(*docker, "container", "inspect", "ovms", comprobar=False)
    if inspeccion.returncode:
        return
    contenedor = json.loads(inspeccion.stdout)[0]
    origen = (proyecto / "modelos/qwen3-4b-int4-ov").resolve()
    if contenedor["Config"]["Labels"].get("gestor-ia.modelo") == MODELO and any(
        m["Destination"] == "/modelo" and Path(m["Source"]).resolve() == origen
        for m in contenedor["Mounts"]
    ):
        comando(*docker, "stop", "--time", "3", contenedor["Id"], limite=15)


def demo(args: argparse.Namespace) -> None:
    ensayo = args.comando == "ensayo"
    wifi = Wifi(ensayo)
    if not verificar(args, wifi, grabacion=not ensayo):
        raise RuntimeError("Corrige las precondiciones antes de continuar.")
    acciones = cargar_acciones()
    registro = SALIDA / f"tiempos-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.csv"
    endpoint = docker_local()
    if (
        comando(
            "docker", "--host", endpoint, "container", "inspect", "ovms", comprobar=False
        ).returncode
        == 0
    ):
        raise RuntimeError("El nombre de contenedor ovms ya está ocupado.")
    print(f"Registro de la toma: {registro}", flush=True)
    with tempfile.TemporaryDirectory(prefix="terminal-", dir=SALIDA) as marcas, ExitStack() as pila:
        terminal = Terminal(args.carpeta_demo, args.ruedas, Path(marcas), endpoint)
        pila.callback(detener_ovms, endpoint, args.carpeta_demo / PROYECTO)
        pila.callback(terminal.cancelar_trabajos)
        toma = Toma(terminal, abrir_navegador(pila), wifi, args.carpeta_demo)
        terminal.mostrar(1)
        with proteger_wifi(wifi):
            ejecutar_tiempos(
                acciones,
                toma.actuar,
                registro,
                ensayo=ensayo,
                desde=args.desde,
                preparar=toma.preparar,
                cuenta_regresiva=terminal.cuenta_regresiva,
            )
    print(f"Toma terminada. Revisa {registro}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comando", choices=("verificar", "reiniciar", "ensayo", "grabar"))
    parser.add_argument("--desde", type=int, choices=range(7, 14), default=7)
    parser.add_argument("--carpeta-demo", type=Path, default=Path("~/demo-limpia"))
    parser.add_argument("--ruedas", type=Path, default=SALIDA / "ruedas")
    parser.add_argument("--resolucion", default=RESOLUCION)
    parser.add_argument("--confirmar-escritorio", action="store_true")
    parser.add_argument("--confirmar-quicktime", action="store_true")
    args = parser.parse_args(argv)
    args.carpeta_demo = args.carpeta_demo.expanduser().resolve()
    args.ruedas = args.ruedas.expanduser().resolve()
    if args.desde != 7 and args.comando != "ensayo":
        parser.error("--desde se usa en ensayo.")
    if sys.platform != "darwin":
        parser.error("La automatización de escritorio requiere macOS.")
    try:
        SALIDA.mkdir(parents=True, exist_ok=True)
        if args.comando == "verificar":
            return 0 if verificar(args, Wifi(False), grabacion=True) else 1
        with (SALIDA / "toma.lock").open("ab") as candado:
            try:
                fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise RuntimeError("Ya hay una toma o un reinicio de demo en curso.") from error
            if args.comando == "reiniciar":
                reiniciar()
            else:
                demo(args)
    except KeyboardInterrupt:
        print("Toma interrumpida.", file=sys.stderr)
        return 130
    except (RuntimeError, ValueError, OSError, sqlite3.Error, subprocess.SubprocessError) as error:
        detalle = getattr(error, "stderr", None)
        print(f"Error: {detalle.strip() if detalle else error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
