"""Muestra en pantalla las escenas 1 a 6 o 14 a 17 del guion, con sus tiempos, para grabarlas.

QuickTime graba; este script cambia de pantalla en el segundo que marca el guion.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from video import grabar

RAIZ = grabar.RAIZ
REPO = "https://github.com/rodolfo010385ia/GestorIA-de-incidenres_AgenteLocal"
MODELO_WEB = "https://huggingface.co/Qwen/Qwen3-4B"
FIN = 150
# Segundo en que aparece cada pantalla. El inicio de cada escena es el de `montar.py`.
PASOS = (
    (0, "tablero"),
    (13, "problema"),
    (25, "perfil"),
    (47, "datos"),
    (60, "diagrama"),
    (85, "modelo"),
    (97, "benchmark"),
    (110, "conversion"),
    (121, "tamanos"),
    (130, "memoria"),
    (141, "alternativa"),
)
# Escenas 14 a 17 (`--cierre`): el segundo 0 es el inicio de la escena 14.
FIN_CIERRE = 90
PASOS_CIERRE = (
    (0, "riesgos"),
    (12, "secretos"),
    (25, "sbom"),
    (35, "politicas"),
    (43, "paquete"),
    (50, "decision"),
    (60, "impedimentos"),
    (70, "cierre"),
    (82, "repositorio"),
)
TERMINAL = """
on run argv
    tell application "Terminal"
        set pestana to do script (item 1 of argv)
        delay 1
        set ventana to first window whose selected tab is pestana
        set bounds of ventana to {0, 45, 1280, 1035}
        return id of ventana as text
    end tell
end run
"""
EN_VENTANA = """
on run argv
    tell application "Terminal"
        set ventana to window id (item 1 of argv as integer)
        if (item 2 of argv) is not "" then do script (item 2 of argv) in selected tab of ventana
        set index of ventana to 1
        activate
    end tell
end run
"""


def seccion(documento: str, titulo: str) -> str:
    """Devuelve la sección `## titulo...` de un Markdown, sin las que siguen."""
    partes = documento.split("\n## ")
    for parte in partes[1:]:
        if parte.startswith(titulo):
            return "## " + parte
    raise ValueError(f"No existe la sección «{titulo}».")


@contextmanager
def tablero(carpeta: Path) -> Iterator[None]:
    """Levanta el tablero con una base aparte, con los 14 incidentes en Nuevo."""
    entorno = os.environ | {
        "DB_RUTA": str(carpeta / "estado.db"),
        "AUDITORIA_RUTA": str(carpeta / "audit.jsonl"),
    }
    cargar = [str(RAIZ / ".venv/bin/python"), "scripts/cargar_datos.py", "--ruta"]
    subprocess.run([*cargar, entorno["DB_RUTA"]], cwd=RAIZ, check=True, capture_output=True)
    proceso = subprocess.Popen(
        [str(RAIZ / "scripts/iniciar_tablero.sh")],
        cwd=RAIZ,
        env=entorno,
        stdout=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{grabar.TABLERO}/_stcore/health", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("El tablero no respondió en 127.0.0.1:8501.")
        yield
    finally:
        os.killpg(proceso.pid, signal.SIGTERM)
        proceso.wait(timeout=10)


def pagina_sbom() -> str:
    """Resume los dos SBOM a partir de sus archivos."""
    bloques = ["<h2>SBOM (CycloneDX)</h2>"]
    for ruta, origen in (
        ("sbom/python.cdx.json", "cyclonedx · dependencias de Python"),
        ("sbom/ovms.cdx.json", "syft · imagen de OVMS"),
    ):
        datos = json.loads((RAIZ / ruta).read_text())
        piezas = datos["components"]
        filas = "".join(
            f"<tr><td>{html.escape(c['name'])}</td>"
            f"<td>{html.escape(str(c.get('version', '')))}</td></tr>"
            for c in piezas[:5]
        )
        bloques.append(
            f"<section><h3>{ruta}</h3><p>{origen} · CycloneDX {datos['specVersion']} · "
            f"<b>{len(piezas)} componentes</b></p><table>{filas}</table>"
            f"<p>… y {len(piezas) - 5} más.</p></section>"
        )
    return "".join(bloques)


def pagina_politicas() -> str:
    columnas = "".join(
        f"<div><h3>politicas/{nombre}.yaml</h3>"
        f"<pre>{html.escape((RAIZ / f'politicas/{nombre}.yaml').read_text())}</pre></div>"
        for nombre in ("bloqueada", "ajustable")
    )
    return (
        "<h2>Política bloqueada y ajustable</h2>"
        f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:1rem;font-size:13px'>"
        f"{columnas}</div>"
    )


class Recorrido:
    def __init__(self, contexto, carpeta: Path, ejecutable: str, cierre: bool) -> None:
        self.ejecutable = ejecutable
        self.puntero = grabar.Toma.puntero
        self.navegador = ejecutable
        self.terminal = ""
        self.cierre = cierre
        self.paginas = {}
        vacias = list(contexto.pages)
        if cierre:
            self._cargar_cierre(contexto)
        else:
            self._cargar_inicio(contexto, carpeta)
        for otra in vacias:
            otra.close()

    def _documentos(self, contexto, *documentos: tuple[str, str]) -> None:
        for clave, ruta in documentos:
            self.paginas[clave] = grabar.abrir_documento(contexto, RAIZ / ruta)

    def _web(self, contexto, clave: str, url: str) -> None:
        # Las pantallas con internet se cargan antes de grabar.
        pagina = contexto.new_page()
        pagina.goto(url, timeout=60000)
        self.paginas[clave] = pagina

    def _cargar_inicio(self, contexto, carpeta: Path) -> None:
        pagina = contexto.new_page()
        pagina.goto(grabar.TABLERO)
        pagina.get_by_text("La máquina", exact=True).first.wait_for(timeout=30000)
        self.paginas["tablero"] = pagina
        problema = carpeta / "problema.md"
        problema.write_text(seccion((RAIZ / "docs/SDD.md").read_text(), "Problema"))
        self.paginas["problema"] = grabar.abrir_documento(contexto, problema)
        self._documentos(
            contexto, ("resultados", "docs/RESULTADOS.md"), ("hardware", "HARDWARE_PLAN.md")
        )
        self._web(contexto, "diagrama", f"{REPO}/blob/main/docs/SDD.md")
        self._web(contexto, "modelo", MODELO_WEB)
        diagrama = self.paginas["diagrama"]
        diagrama.wait_for_timeout(4000)
        diagrama.locator("[data-type='mermaid'], .js-render-target, iframe").first.wait_for(
            state="attached", timeout=30000
        )

    def _cargar_cierre(self, contexto) -> None:
        self._documentos(
            contexto,
            ("riesgos", "RISKS.md"),
            ("resultados", "docs/RESULTADOS.md"),
            ("soberania", "SOVEREIGNTY.md"),
        )
        for clave, cuerpo in (("sbom", pagina_sbom()), ("politicas", pagina_politicas())):
            pagina = contexto.new_page()
            pagina.set_content(
                f"<meta charset='utf-8'><title>{clave}</title>"
                "<style>body{font:20px system-ui;margin:1.5rem auto;max-width:1300px;"
                "padding:0 1rem}td{border:1px solid #b7bec7;padding:.2rem .8rem}"
                "table{border-collapse:collapse}pre{white-space:pre-wrap;background:#edf1f5;"
                "padding:.8rem}</style>" + cuerpo
            )
            self.paginas[clave] = pagina
        self._web(contexto, "repositorio", REPO)

    def preparar_terminal(self) -> None:
        carpeta = Path.home() / "demo-limpia" if self.cierre else RAIZ
        inicio = f"cd {shlex.quote(str(carpeta))} && PROMPT='%1~ %# ' && clear"
        self.terminal = grabar.osascript(TERMINAL, inicio).strip()
        if not self.cierre:
            grabar.comando("open", "-a", "Activity Monitor")

    def _mostrar(self, clave: str):
        pagina = self.actual = self.paginas[clave]
        pagina.bring_to_front()
        grabar.traer_navegador(self.ejecutable)
        return pagina

    def _ir_a(self, clave: str, localizador: Callable, bloque: str = "start") -> None:
        pagina = self._mostrar(clave)
        objetivo = localizador(pagina).first
        objetivo.evaluate(
            """(e, bloque) => { e.scrollIntoView({block: bloque, behavior: 'instant'});
            e.style.outline = '5px solid #facc15';
            setTimeout(() => e.style.removeProperty('outline'), 3000); }""",
            bloque,
        )
        pagina.wait_for_timeout(700)
        grabar.Toma._senalar(self, objetivo)

    def _en_terminal(self, orden: str) -> None:
        if self.terminal:
            grabar.osascript(EN_VENTANA, self.terminal, orden)

    def paso(self, nombre: str) -> None:
        titulo = lambda texto: lambda p: p.get_by_role("heading", name=texto)  # noqa: E731
        if nombre == "tablero":
            self._mostrar("tablero")
        elif nombre == "problema":
            self._ir_a("problema", titulo("Problema"))
        elif nombre == "perfil":
            self._en_terminal("clear; scripts/perfil_maquina.sh")
        elif nombre == "datos":
            self._en_terminal(
                "clear; head -5 datos/incidentes/INC-101.json; head -n 6 datos/README.md"
            )
        elif nombre == "diagrama":
            diagrama = lambda p: p.locator("section[data-type='mermaid']")  # noqa: E731
            self._ir_a("diagrama", diagrama, "center")
        elif nombre == "modelo":
            self._mostrar("modelo")
        elif nombre == "benchmark":
            self._ir_a("resultados", titulo("Benchmark de los dos modelos"))
        elif nombre == "conversion":
            self._ir_a("hardware", titulo("Modelos y conversión"))
        elif nombre == "tamanos":
            tabla = lambda p: p.locator("table", has_text="Exportación INT4")  # noqa: E731
            self._ir_a("hardware", tabla, "center")
        elif nombre == "memoria":
            self._ir_a("hardware", titulo("Memoria y latencia"))
        elif nombre == "alternativa":
            self._ir_a("hardware", titulo("Alternativa de infraestructura"))
        elif nombre == "riesgos":
            self._ir_a("riesgos", titulo("1. Matriz de riesgos"))
        elif nombre == "secretos":
            self._ir_a("resultados", titulo("Mitigación de secretos"))
        elif nombre in {"sbom", "politicas", "repositorio"}:
            self._mostrar(nombre)
        elif nombre == "paquete":
            self._en_terminal(f"clear; shasum -a 256 -c {grabar.ZIP}.sha256")
        elif nombre == "decision":
            self._ir_a("soberania", titulo("5. Decisión de liberación"))
        elif nombre == "impedimentos":
            self._ir_a("soberania", titulo("Qué impide liberarlo"))
        elif nombre == "cierre":
            self._ir_a("riesgos", titulo("4. Cierre"))


def recorrer(capturas: Path | None, cierre: bool) -> None:
    from playwright.sync_api import sync_playwright

    grabar.SALIDA.mkdir(parents=True, exist_ok=True)
    ancho, alto = grabar.tamano_pantalla()
    pasos, fin = (PASOS_CIERRE, FIN_CIERRE) if cierre else (PASOS, FIN)
    escenas = "14 a 17" if cierre else "1 a 6"
    with tempfile.TemporaryDirectory(prefix="escenas-", dir=grabar.SALIDA) as temporal:
        carpeta = Path(temporal)
        (carpeta / "perfil/Default").mkdir(parents=True)
        zoom = math.log(1 if capturas else grabar.ZOOM) / math.log(1.2)
        (carpeta / "perfil/Default/Preferences").write_text(
            json.dumps({"partition": {"default_zoom_level": {"x": zoom}}})
        )
        servidor = nullcontext() if cierre else tablero(carpeta)
        with servidor, sync_playwright() as playwright:
            ejecutable = playwright.chromium.executable_path
            contexto = playwright.chromium.launch_persistent_context(
                carpeta / "perfil",
                headless=False,
                no_viewport=not capturas,
                viewport={"width": 1463, "height": 788} if capturas else None,
                args=[f"--window-size={ancho},{alto - 45}", "--window-position=0,45"],
            )
            # Solo en la página principal: el diagrama de GitHub va en un marco aparte.
            contexto.add_init_script(f"if (window === window.top) {{{grabar.PUNTERO}}}")
            recorrido = Recorrido(contexto, carpeta, ejecutable, cierre)
            if capturas:
                capturas.mkdir(parents=True, exist_ok=True)
                for segundo, nombre in pasos:
                    recorrido.paso(nombre)
                    pagina = recorrido.actual
                    pagina.wait_for_timeout(1500)
                    pagina.screenshot(path=capturas / f"{segundo:03d}-{nombre}.png")
                return
            recorrido.preparar_terminal()
            recorrido._mostrar(pasos[0][1])
            print("Listo. Inicia la grabación de pantalla completa con QuickTime.", flush=True)
            input("Cuando ya esté grabando, pulsa Enter (hay 8 segundos antes de empezar): ")
            recorrido._mostrar(pasos[0][1])
            time.sleep(8)
            cero = time.monotonic()
            for segundo, nombre in pasos:
                time.sleep(max(0.0, cero + segundo - time.monotonic()))
                print(f"{segundo:3d} s · {nombre}", flush=True)
                recorrido.paso(nombre)
            time.sleep(max(0.0, cero + fin + 3 - time.monotonic()))
            print(f"Fin de las escenas {escenas}. Detén la grabación.", flush=True)
            contexto.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capturas", type=Path, help="solo guarda una captura de cada pantalla")
    parser.add_argument("--cierre", action="store_true", help="escenas 14 a 17 en vez de 1 a 6")
    args = parser.parse_args(argv)
    try:
        recorrer(args.capturas, args.cierre)
    except KeyboardInterrupt:
        print("Interrumpido.", file=sys.stderr)
        return 130
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
