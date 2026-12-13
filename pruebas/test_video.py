"""Pruebas de la toma y el montaje sin abrir Terminal, Chromium, Docker ni la red."""

import csv
import re
import signal
import subprocess
from decimal import Decimal
from pathlib import Path

import pytest

from video import escenas, grabar, montar


class Reloj:
    def __init__(self) -> None:
        self.valor = 0.0

    def ahora(self) -> float:
        return self.valor

    def dormir(self, segundos: float) -> None:
        self.valor += segundos


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(newline="") as archivo:
        return list(csv.DictReader(archivo))


def test_acciones_coinciden_con_el_guion() -> None:
    guion = (grabar.RAIZ / "docs/GUION_VIDEO.md").read_text()
    tabla = guion.split("## Línea de tiempo de la toma")[1].split("## Narración por escena")[0]
    esperadas = []
    for linea in tabla.splitlines():
        if re.match(r"^\| \d:\d\d", linea):
            tiempo, _, escena, tipo, detalle, _ = (p.strip() for p in linea.split("|")[1:-1])
            minutos, segundos = map(int, tiempo.split(":"))
            esperadas.append((60 * minutos + segundos, int(escena), tipo.strip("`"), detalle))
    acciones = grabar.cargar_acciones()
    assert [(a.segundo, a.escena, a.tipo, a.detalle) for a in acciones] == esperadas
    assert all(a.narracion == a.escena for a in acciones)
    assert all(a.segundo < b.segundo for a, b in zip(acciones, acciones[1:], strict=False))


def test_espera_desplaza_las_acciones_y_las_marcas_de_montaje(tmp_path: Path) -> None:
    reloj = Reloj()

    def preparar(clave: str) -> None:
        if clave == "memoria":
            reloj.dormir(6.25)

    registro = tmp_path / "tiempos.csv"
    grabar.ejecutar_tiempos(
        grabar.cargar_acciones(),
        lambda *_: "doble",
        registro,
        ensayo=True,
        reloj=reloj.ahora,
        dormir=reloj.dormir,
        preparar=preparar,
    )

    filas = _filas(registro)
    assert [fila["accion"] for fila in filas] == list(grabar.IDS)
    assert filas[0]["segundo_real"] == "0.000"
    memoria, tablero = filas[5:7]
    assert memoria["segundo_real"] == "42.000"
    assert memoria["segundo_visible"] == "48.250"
    assert memoria["desfase"] == "6.250"
    assert tablero["segundo_real"] == "50.250"
    assert tablero["desfase"] == "6.250"
    marcas = montar.leer_marcas(registro, Decimal(150))
    assert marcas[7] == Decimal(150)
    assert marcas[8] == Decimal("198.250")
    assert marcas[14] == Decimal("366.250")


def test_ensayo_desde_escena_prepara_el_contexto(tmp_path: Path) -> None:
    reloj = Reloj()
    vistas = []
    registro = tmp_path / "parcial.csv"

    def actuar(clave: str, accion: grabar.Accion) -> str:
        vistas.append((clave, accion.escena))
        return ""

    grabar.ejecutar_tiempos(
        grabar.cargar_acciones(),
        actuar,
        registro,
        ensayo=True,
        desde=12,
        reloj=reloj.ahora,
        dormir=reloj.dormir,
    )
    assert [clave for clave, _ in vistas] == list(grabar.IDS)
    filas = _filas(registro)
    assert filas[0]["escena"] == "12"
    assert filas[0]["segundo_guion"] == "140"
    assert filas[0]["segundo_real"] == "0.000"
    with pytest.raises(ValueError, match="completa"):
        montar.leer_marcas(registro, Decimal(150))


def test_log_conserva_la_fila_interrumpida(tmp_path: Path) -> None:
    reloj = Reloj()

    def actuar(clave: str, _accion: grabar.Accion) -> str:
        if clave == "ovms":
            raise KeyboardInterrupt
        return ""

    registro = tmp_path / "interrumpido.csv"
    with pytest.raises(KeyboardInterrupt):
        grabar.ejecutar_tiempos(
            grabar.cargar_acciones(),
            actuar,
            registro,
            ensayo=False,
            reloj=reloj.ahora,
            dormir=reloj.dormir,
        )
    assert [(f["accion"], f["estado"]) for f in _filas(registro)] == [
        ("listar", "ok"),
        ("instalar", "ok"),
        ("ovms", "error"),
    ]


@pytest.fixture
def red(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    energia = ["on"]

    def ejecutar(*args: str, **_opciones) -> subprocess.CompletedProcess[str]:
        if args[1] == "-setairportpower":
            energia.append(args[-1])
        return subprocess.CompletedProcess(args, 0, f"Wi-Fi Power (en0): {energia[-1].title()}\n")

    monkeypatch.setattr(grabar, "comando", ejecutar)
    return energia


@pytest.mark.parametrize("interrupcion", [RuntimeError("fallo"), KeyboardInterrupt(), None])
def test_wifi_se_restaura(red: list[str], interrupcion: BaseException | None) -> None:
    wifi = grabar.Wifi(ensayo=False)
    wifi.interfaz = "en0"

    def toma() -> None:
        with grabar.proteger_wifi(wifi):
            wifi.apagar()
            assert red[-1] == "off"
            if interrupcion:
                raise interrupcion

    if interrupcion:
        with pytest.raises(type(interrupcion)):
            toma()
    else:
        toma()
    assert red == ["on", "off", "on"]
    assert wifi.encendido()


def test_wifi_se_restaura_ante_sigterm(red: list[str]) -> None:
    wifi = grabar.Wifi(ensayo=False)
    wifi.interfaz = "en0"
    anterior = signal.getsignal(signal.SIGTERM)
    with pytest.raises(KeyboardInterrupt, match="SIGTERM"), grabar.proteger_wifi(wifi):
        wifi.apagar()
        manejador = signal.getsignal(signal.SIGTERM)
        manejador(signal.SIGTERM, None)
    assert signal.getsignal(signal.SIGTERM) == anterior
    assert red == ["on", "off", "on"]


def test_ensayo_no_cambia_wifi(red: list[str]) -> None:
    wifi = grabar.Wifi(ensayo=True)
    with grabar.proteger_wifi(wifi):
        assert "simulado" in wifi.apagar()
    assert red == ["on"]


def test_terminal_configura_pip_con_uri_local(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invocaciones = []

    def osascript(*args: str) -> str:
        invocaciones.append(args)
        return "1,/dev/ttys001,1,/dev/ttys002,2,/dev/ttys003"

    monkeypatch.setattr(grabar, "osascript", osascript)
    ruedas = tmp_path / "ruedas de demo"
    terminal = grabar.Terminal(tmp_path, ruedas, tmp_path, "unix:///tmp/docker.sock")
    assert "PIP_NO_INDEX=1" in invocaciones[0][1]
    assert f"PIP_FIND_LINKS={ruedas.as_uri()}" in invocaciones[0][1]
    terminal.lanzar(1, "ls")
    assert '"$VIDEO_MARCAS/1.rc"' in invocaciones[-1][-1]
    assert str(tmp_path) not in invocaciones[-1][-1]


def test_comandos_visibles_eligen_la_orden_del_guion(tmp_path: Path) -> None:
    class TerminalFalsa:
        def __init__(self) -> None:
            self.comandos = []

        def lanzar(self, pestana: int, orden: str) -> Path:
            self.comandos.append((pestana, orden))
            return tmp_path

        def esperar(self, _marca: Path, _limite: float) -> None:
            pass

    toma = grabar.Toma.__new__(grabar.Toma)
    toma.term = TerminalFalsa()
    toma.proyecto = tmp_path
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/iniciar_ovms.sh").touch()
    acciones = dict(zip(grabar.IDS, grabar.cargar_acciones(), strict=True))
    for clave in ("listar", "instalar", "ovms", "memoria"):
        toma.actuar(clave, acciones[clave])
    listado, instalacion, arranque, memoria = toma.term.comandos
    assert listado == (1, "ls")
    assert instalacion[0] == 1 and instalacion[1].endswith("make setup && make datos")
    assert arranque[0] == 2 and arranque[1].endswith("scripts/perfil_maquina.sh && make ovms")
    assert memoria[0] == 3 and memoria[1].startswith("docker stats ovms")


def test_reintenta_el_clic_si_streamlit_conserva_el_caso_pendiente(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proyecto = tmp_path / "gestor-ia-incidentes"
    salida = proyecto / "salidas/INC-101.json"
    salida.parent.mkdir(parents=True)
    clics = []

    class Boton:
        def click(self) -> None:
            clics.append("Aprobar")
            if len(clics) == 2:
                salida.write_text("{}")

        def is_visible(self) -> bool:
            return True

        def is_enabled(self) -> bool:
            return True

    class Pagina:
        def bring_to_front(self) -> None:
            pass

    def esperar(condicion, _limite: float, mensaje: str) -> None:
        if not condicion():
            raise RuntimeError(mensaje)

    toma = grabar.Toma.__new__(grabar.Toma)
    toma.tablero = Pagina()
    toma.proyecto = proyecto
    monkeypatch.setattr(toma, "_revision", lambda: Boton())
    monkeypatch.setattr(toma, "_senalar", lambda _boton: None)
    monkeypatch.setattr(grabar, "esperar", esperar)
    toma._aprobar()
    assert clics == ["Aprobar", "Aprobar"]


@pytest.mark.parametrize(
    ("url", "esperado"),
    [
        ("http://127.0.0.1:8501", True),
        ("ws://127.0.0.1:8501/_stcore/stream", True),
        ("https://github.com/", False),
        ("http://127.0.0.1:8501@ejemplo.invalid/", False),
        ("http://127.0.0.1:8502/", False),
        ("wss://ejemplo.invalid/", False),
    ],
)
def test_rutas_permitidas_del_navegador(url: str, esperado: bool) -> None:
    assert grabar.url_local(url) is esperado


def test_ffmpeg_usa_la_marca_real_de_cada_escena(tmp_path: Path) -> None:
    pistas = [
        montar.Pista(7, tmp_path / "escena-07.m4a", Decimal("151.125")),
        montar.Pista(8, tmp_path / "escena-08.m4a", Decimal("198.250")),
    ]
    comando = montar.comando_ffmpeg(
        tmp_path / "captura.mov",
        pistas,
        Decimal("452.5"),
        tmp_path / "final.mp4",
    )
    filtros = comando[comando.index("-filter_complex") + 1]
    assert "[1:a:0]" in filtros and "adelay=151125:all=1[a1]" in filtros
    assert "[2:a:0]" in filtros and "adelay=198250:all=1[a2]" in filtros
    assert "[a1][a2]amix=inputs=2" in filtros
    assert comando[comando.index("-t") + 1] == "452.5"
    assert comando[comando.index("-c:v") + 1] == "libx264"
    assert comando[comando.index("-c:a") + 1] == "aac"


def test_narracion_mayor_a_la_escena_avisa(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    monkeypatch.setattr(montar, "informacion", lambda *_: Decimal(20))
    marcas = {escena: Decimal(10 * escena) for escena in range(1, 18)}
    pistas = montar.preparar_pistas(marcas, tmp_path, Decimal(200))
    assert len(pistas) == 17
    assert "escena 01, narración 20.00 s, escena 10.00 s" in capsys.readouterr().err


def test_aceleracion_recorre_las_marcas_posteriores() -> None:
    esperas = [(Decimal(100), Decimal(180)), (Decimal(300), Decimal(340))]
    factor = Decimal(8)
    assert montar.acortar(Decimal(50), esperas, factor) == 50
    assert montar.acortar(Decimal(140), esperas, factor) == 105
    assert montar.acortar(Decimal(200), esperas, factor) == 130
    assert montar.acortar(Decimal(400), esperas, factor) == 295


def test_solo_se_aceleran_las_filas_de_dictamen(tmp_path: Path) -> None:
    registro = tmp_path / "tiempos.csv"
    registro.write_text(
        "accion,segundo_real,segundo_visible\n"
        "memoria,42,60\n"
        "dictamen,108,221\n"
        "dictamen_offline,318,319\n",
        encoding="utf-8",
    )
    assert montar.leer_esperas(registro, Decimal(150)) == [(258, 371)]


def test_ffmpeg_rotula_la_espera_acelerada(tmp_path: Path) -> None:
    esperas = [(Decimal(100), Decimal(180))]
    comando = montar.comando_ffmpeg(
        tmp_path / "base.mov", [], Decimal(400), tmp_path / "v.mp4", esperas, Decimal(8)
    )
    filtro = comando[comando.index("-filter_complex") + 1]
    assert "setpts=(PTS-STARTPTS)/8" in filtro
    assert "80 s reales · video acelerado 8x" in filtro
    assert "concat=n=3" in filtro
    assert "[video]" in comando
    assert "-vf" not in comando
    assert "[voz]" not in comando


@pytest.mark.parametrize(
    ("salida", "hay"),
    [("  interface: en0\n", True), ("", False)],
)
def test_ruta_ipv4_se_lee_de_la_salida(
    monkeypatch: pytest.MonkeyPatch, salida: str, hay: bool
) -> None:
    # `route` devuelve 0 en ambos casos: solo la salida los distingue.
    monkeypatch.setattr(
        grabar, "comando", lambda *args, **_: subprocess.CompletedProcess(args, 0, salida)
    )
    assert grabar.hay_ruta_ipv4() is hay


def test_las_escenas_1_a_6_siguen_los_tiempos_del_montaje() -> None:
    segundos = [segundo for segundo, _ in escenas.PASOS]
    assert segundos == sorted(segundos) and segundos[-1] < escenas.FIN
    assert set(montar.INICIO_INTRO) <= set(segundos)
    for titulo in ("Problema", "Arquitectura"):
        assert escenas.seccion((grabar.RAIZ / "docs/SDD.md").read_text(), titulo)


def test_las_escenas_14_a_17_siguen_los_tiempos_del_montaje() -> None:
    segundos = [segundo for segundo, _ in escenas.PASOS_CIERRE]
    assert segundos == sorted(segundos) and segundos[-1] < escenas.FIN_CIERRE
    assert set(montar.INICIO_CIERRE) <= set(segundos)
    assert "7022 componentes" in escenas.pagina_sbom()
