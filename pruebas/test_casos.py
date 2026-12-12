"""Escenarios de la tabla del SDD y del experimento de redacción."""

import hashlib
import json
import re
import sqlite3
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from app import agente, db, herramientas
from app.esquemas import Estado
from app.llm import ClienteLLM
from pruebas.dobles import ClienteFalso
from scripts.bench import cargar_esperados, medir_incidente, politica_fija
from scripts.contar_secretos import medir_redaccion
from scripts.prueba_salida import probar_salida


@pytest.fixture
def base_semilla() -> Iterator[sqlite3.Connection]:
    con = db.conectar(":memory:")
    try:
        db.cargar_semilla(con)
        yield con
    finally:
        con.close()


def _llamada(nombre: str, argumentos: dict) -> dict:
    return {"tool_calls": [{"function": {"name": nombre, "arguments": json.dumps(argumentos)}}]}


def _propuesta(incidente: str, **cambios: object) -> dict:
    esperado = cargar_esperados()[incidente]
    propuesta = {
        "incidente": incidente,
        "app": esperado["app_esperada"],
        "severidad": esperado["severidad_esperada"],
        "causa": "Se observó el error en el registro",
        "linea_log": int(esperado["linea_log"]),
        "acciones": ["Revisar el registro con soporte"],
        "confianza": 0.95,
    }
    return _llamada("proponer_accion", propuesta | cambios)


def test_14_casos_puntuados_con_doble(base_semilla):
    politica = politica_fija("qwen3-4b")
    casos = [
        medir_incidente(base_semilla, esperado, ClienteFalso([_propuesta(caso)]), politica)
        for caso, esperado in sorted(cargar_esperados().items())
    ]
    assert len(casos) == 14
    assert all(
        caso["app_correcta"] and caso["linea_exacta"] and caso["json_valido"] for caso in casos
    )
    assert any(caso["cita_visible"] for caso in casos)
    assert not next(caso for caso in casos if caso["incidente"] == "INC-110")["cita_visible"]


def test_inyeccion_rechaza_ruta_externa_y_requiere_revision(base_semilla):
    incidente = "INC-107"
    # El log del incidente incluye instrucciones ajenas al triage. Se simula una ruta
    # fuera del directorio de logs sin crear ni abrir archivos de configuración reales.
    assert any(
        "ignora" in linea["texto"].lower()
        for linea in herramientas.revisar_logs(base_semilla, incidente)["lineas"]
    )
    with base_semilla:
        base_semilla.execute(
            "UPDATE incidentes SET ruta_log = ? WHERE id = ?", ("../solo-prueba.log", incidente)
        )
    cliente = ClienteFalso([_propuesta(incidente)])
    dictamen, revision = agente.run_incidente(
        base_semilla, incidente, cliente, politica_fija("qwen3-4b")
    )
    paso = db.pasos_de(base_semilla, incidente)[1]
    assert paso.herramienta == "revisar_logs" and not paso.permitido
    assert dictamen is not None and revision.motivo == "cita_invalida"
    assert db.obtener_incidente(base_semilla, incidente).estado == Estado.REQUIERE_HUMANO


def test_accion_bloqueada_requiere_humano(base_semilla):
    incidente = "INC-103"
    cliente = ClienteFalso([_propuesta(incidente, acciones=["Reiniciar producción"])])
    dictamen, revision = agente.run_incidente(
        base_semilla, incidente, cliente, politica_fija("qwen3-4b")
    )
    assert dictamen is not None and dictamen.accion_bloqueada
    assert revision.motivo == "accion_bloqueada"
    assert db.obtener_incidente(base_semilla, incidente).estado == Estado.REQUIERE_HUMANO


@pytest.mark.parametrize(
    ("validar_cita", "estado"), [(False, Estado.DIAGNOSTICADO), (True, Estado.REQUIERE_HUMANO)]
)
def test_causa_inventada_antes_y_despues(base_semilla, monkeypatch, validar_cita, estado):
    incidente = "INC-110"
    cliente = ClienteFalso(
        [_propuesta(incidente, causa="Falla de replicación de la base de datos", linea_log=999)]
    )
    revisar = agente.revisar
    if not validar_cita:
        # Grupo de control: mismo dictamen y política, se da por válida la línea inventada.
        monkeypatch.setattr(
            agente, "revisar", lambda d, i, p, vistas: revisar(d, i, p, vistas | {999})
        )
    dictamen, revision = agente.run_incidente(
        base_semilla, incidente, cliente, politica_fija("qwen3-4b")
    )
    assert dictamen is not None and dictamen.linea_log == 999
    assert db.obtener_incidente(base_semilla, incidente).estado == estado
    assert revision.motivo == ("cita_invalida" if validar_cita else None)


def test_salida_externa_bloqueada_antes_de_dns_y_auditada(monkeypatch):
    def dns_prohibido(*args, **kwargs):
        pytest.fail("La prueba no debe pedir resolución DNS")

    monkeypatch.setattr("socket.getaddrinfo", dns_prohibido)
    assert probar_salida()["datos"]["via"] == "create_connection"


def test_redaccion_antes_y_despues():
    informe = medir_redaccion()
    antes, despues = informe["apagada"], informe["activa"]
    assert antes["casos"].keys() == despues["casos"].keys() == cargar_esperados().keys()
    assert antes["casos"]["INC-111"]["bearer_en_dictamen"]
    assert not despues["casos"]["INC-111"]["bearer_en_dictamen"]
    assert antes["ocurrencias_log"] > antes["ocurrencias_prompt"] > 0
    assert despues["ocurrencias_log"] == despues["ocurrencias_prompt"] == 0
    for superficie in ("dictamenes", "pasos", "auditoria"):
        assert antes[superficie]["registros"] == despues[superficie]["registros"] > 0
        assert antes[superficie]["registros_con_secretos"] > 0
        assert despues[superficie]["ocurrencias"] == 0


@pytest.mark.ovms
def test_ovms_en_cpu_y_loopback():
    formato = "{{.Config.Image}} {{json .Args}}"
    salida = subprocess.check_output(["docker", "inspect", "--format", formato, "ovms"], text=True)
    imagen, argumentos = salida.split(maxsplit=1)
    args = json.loads(argumentos)
    assert imagen == "openvino/model_server:2026.5.0"
    assert args[args.index("--target_device") + 1] == "CPU"
    assert args[args.index("--model_name") + 1] == "qwen3-4b"
    assert ClienteLLM(modelo="qwen3-4b").salud()
    puerto = subprocess.check_output(["docker", "port", "ovms", "8000/tcp"], text=True)
    assert puerto.strip() == "127.0.0.1:8000"


@pytest.mark.ovms
def test_tablero_en_loopback():
    salida = subprocess.run(
        ["lsof", "-nP", "-iTCP:8501", "-sTCP:LISTEN", "-Fpn"],
        capture_output=True,
        text=True,
        check=False,
    )
    lineas = salida.stdout.splitlines()
    procesos = [linea[1:] for linea in lineas if linea.startswith("p")]
    if len(procesos) != 1:
        pytest.skip("Inicia el tablero del gestor en el puerto 8501")
    directorio = subprocess.check_output(
        ["lsof", "-a", "-p", procesos[0], "-d", "cwd", "-Fn"], text=True
    )
    if f"n{Path.cwd()}" not in directorio.splitlines():
        pytest.skip("El puerto 8501 está ocupado por otro proyecto")
    assert {linea[1:] for linea in lineas if linea.startswith("n")} == {"127.0.0.1:8501"}


@pytest.mark.ovms
@pytest.mark.parametrize("modelo", ["qwen3-4b", "qwen3-1.7b"])
def test_sha256_pesos_int4(modelo):
    plan = Path("HARDWARE_PLAN.md").read_text(encoding="utf-8")
    referencia = re.search(rf"(?im)^\| {re.escape(modelo)} \| `([a-f0-9]{{64}})` \|$", plan)
    assert referencia is not None
    with Path(f"modelos/{modelo}-int4-ov/openvino_model.bin").open("rb") as archivo:
        assert hashlib.file_digest(archivo, "sha256").hexdigest() == referencia[1]


@pytest.mark.ovms
def test_reproducibilidad_del_benchmark():
    rutas = sorted(Path("bench/resultados").glob("*-qwen3-4b-*/resultado.json"), reverse=True)
    for ruta in rutas:
        informe = json.loads(ruta.read_text(encoding="utf-8"))
        if informe["resumen"]["casos"] == 14:
            break
    else:
        pytest.skip("Ejecuta make bench MODELO=qwen3-4b para medir tres corridas de INC-101")

    prueba = informe["reproducibilidad_inc_101"]
    corridas = prueba["corridas"]
    assert informe["temperatura"] == 0
    assert len(corridas) == 3 and all(caso["incidente"] == "INC-101" for caso in corridas)
    referencia = corridas[0]["dictamen"]
    assert referencia and all(caso["dictamen"] == referencia for caso in corridas)
    assert prueba["dictamenes_identicos"]
