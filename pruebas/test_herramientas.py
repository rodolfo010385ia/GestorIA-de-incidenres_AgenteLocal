"""Pruebas de las herramientas del agente: sandbox, redacción, lista cerrada y auditoría."""

import io
import json
import re
import shutil
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import db, herramientas
from app.esquemas import Ejecucion, Estado
from app.politicas import Politicas, cargar_politicas

REPO = Path(__file__).resolve().parents[1]
IDS = [f"INC-{n}" for n in range(101, 115)]
NOMBRES = ["leer_incidente", "revisar_logs", "buscar_kb", "consultar_historial", "proponer_accion"]

# Detector independiente de `app/redaccion.py`.
SECRETO = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.-]+"
    r"|(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"
    r"|(?<=Bearer )[\w.\-]{8,}"
    r"|demo_\w*(?:key|tok|live)\w*"
    r"|Clave\w*Demo\w*|PassDemo\w*"
)


@pytest.fixture
def politicas() -> Politicas:
    return cargar_politicas(
        str(REPO / "politicas" / "bloqueada.yaml"), str(REPO / "politicas" / "ajustable.yaml")
    )


@pytest.fixture
def base(con: sqlite3.Connection, tmp_repo: Path) -> sqlite3.Connection:
    """La base de conftest, con los datos sintéticos copiados a un repositorio temporal."""
    shutil.copytree(REPO / "datos", tmp_repo / "datos", dirs_exist_ok=True)
    con.row_factory = sqlite3.Row
    db.cargar_semilla(con)
    return con


@pytest.fixture
def ejecucion(base: sqlite3.Connection) -> int:
    return db.abrir_ejecucion(
        base,
        Ejecucion(
            incidente_id="INC-101", modo="pasos", modelo="qwen3-4b", inicio=datetime.now(UTC)
        ),
    )


@pytest.fixture
def eventos(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    registrados: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        herramientas.auditoria, "registrar", lambda e, **d: registrados.append((e, d))
    )
    return registrados


def _dictamen(**cambios) -> dict:
    return {
        "incidente": "INC-101",
        "app": "Portal RH",
        "severidad": "Media",
        "causa": "no está en el log",
        "linea_log": None,
        "acciones": ["Revisar la configuración"],
        "confianza": 0.8,
    } | cambios


def _cambiar_ruta(con: sqlite3.Connection, ruta: str) -> None:
    with con:
        con.execute("UPDATE incidentes SET ruta_log = ? WHERE id = 'INC-101'", (ruta,))


# --------------------------------------------------------------------------- camino feliz


def test_leer_incidente(base) -> None:
    salida = herramientas.leer_incidente(base, "INC-101")
    assert salida["incidente"]["id"] == "INC-101"
    assert salida["app"]["nombre"]
    json.dumps(salida)


def test_leer_incidente_redacta(base) -> None:
    with base:
        base.execute(
            "UPDATE incidentes SET descripcion = 'escribe a ana@empresa-demo.mx' "
            "WHERE id = 'INC-101'"
        )
    salida = herramientas.leer_incidente(base, "INC-101")
    assert salida["incidente"]["descripcion"] == "escribe a [REDACTADO:correo]"


def test_revisar_logs(base) -> None:
    salida = herramientas.revisar_logs(base, "INC-101", desde=5, max_lineas=3)
    assert set(salida) == {"archivo", "lineas", "redacciones"}
    assert [x["n"] for x in salida["lineas"]] == [5, 6, 7]


def test_revisar_logs_maximo_400(base, tmp_repo) -> None:
    (tmp_repo / "datos/logs/INC-101.log").write_text("linea\n" * 1000, encoding="utf-8")
    assert len(herramientas.revisar_logs(base, "INC-101")["lineas"]) == 400
    with pytest.raises(ValueError):
        herramientas.revisar_logs(base, "INC-101", max_lineas=401)


def test_revisar_logs_redacta_pem_partido_en_lineas(base, tmp_repo) -> None:
    """Compuerta A (T07): el cuerpo de un PEM no se filtra aunque se redacte por línea,
    tampoco si la lectura empieza a la mitad del bloque."""
    log = (
        "INFO arranque\n-----BEGIN PRIVATE KEY-----\nMIIEDemoFicticio0001\n"
        "QUJDRGVtb0ZpY3RpY2lv\n-----END PRIVATE KEY-----\nINFO listo\n"
    )
    (tmp_repo / "datos/logs/INC-101.log").write_text(log, encoding="utf-8")
    for desde in (1, 3):
        salida = herramientas.revisar_logs(base, "INC-101", desde=desde)
        texto = json.dumps(salida)
        assert "MIIEDemoFicticio" not in texto and "QUJDRGVtb0" not in texto
        assert salida["lineas"][-1]["texto"] == "INFO listo"


def test_revisar_logs_sin_redaccion_solo_para_medir(base) -> None:
    crudo = herramientas.revisar_logs(base, "INC-101", redactar_texto=False)
    assert crudo["redacciones"] == {}
    assert SECRETO.search(json.dumps(crudo))


def test_buscar_kb_e_historial(base) -> None:
    incidente = herramientas.leer_incidente(base, "INC-101")
    nombre = incidente["app"]["nombre"]
    assert 0 < len(herramientas.buscar_kb(base, nombre + " error")["resultados"]) <= 3
    assert 0 < len(herramientas.consultar_historial(base, nombre)["incidentes"]) <= 5


@pytest.mark.parametrize(
    ("funcion", "argumentos"),
    [
        (herramientas.leer_incidente, ("",)),
        (herramientas.revisar_logs, ("INC-101", 0)),
        (herramientas.buscar_kb, ("x", 4)),
        (herramientas.consultar_historial, ("Portal RH", 6)),
    ],
)
def test_entrada_invalida(base, funcion, argumentos) -> None:
    with pytest.raises(ValueError):
        funcion(base, *argumentos)


# --------------------------------------------------------------------------- dictamen


def test_proponer_accion_no_guarda(base) -> None:
    salida = herramientas.proponer_accion(base, 1, _dictamen(), [])
    assert salida["accion_bloqueada"] is False
    assert base.execute("SELECT COUNT(*) FROM dictamenes").fetchone()[0] == 0
    assert db.obtener_incidente(base, "INC-101").estado == Estado.NUEVO


@pytest.mark.parametrize(
    ("accion", "bloqueada"),
    [
        ("REINICIAR PRODUCCION esta noche", True),
        ("Reiniciar   el\nservidor", True),
        ("Anular la orden", True),
        ("Ejecutar DROP TABLE usuarios", True),
        ("Desactivar la redaccion", True),
        ("Aumentar el registro granular", False),
        ("Revisar el truncated output", False),
        # Compuerta A (T07): conjugaciones y palabras intermedias.
        ("Reinicia producción ya", True),
        ("Reiniciar el servicio en producción", True),
        ("eliminar los registros viejos", True),
        ("Borra todos los datos del lote", True),
        ("Desactiva la guardia de red", True),
        ("Rotar las credenciales del servicio", True),
        ("Ejecutar DELETE FROM pedidos", True),
        ("Correr rm -rf /var/log/app", True),
        ("Revisar el borrador de datos", False),
        ("Reiniciar el pod y validar en staging", False),
        ("Revisar la anulación del lote", False),
        ("Renovar el certificado TLS de auth-svc", False),
    ],
)
def test_acciones_bloqueadas(base, politicas, accion, bloqueada) -> None:
    salida = herramientas.proponer_accion(
        base, 1, _dictamen(acciones=[accion]), politicas.acciones_bloqueadas
    )
    assert salida["accion_bloqueada"] is bloqueada


def test_modelo_no_puede_bajar_la_alerta(base, politicas) -> None:
    salida = herramientas.proponer_accion(
        base,
        1,
        _dictamen(acciones=["borrar datos"], accion_bloqueada=False),
        politicas.acciones_bloqueadas,
    )
    assert salida["accion_bloqueada"] is True


@pytest.mark.parametrize(
    "cambios", [{"confianza": 1.5}, {"confianza": "0.9"}, {"acciones": []}, {"ejecutar": "rm"}]
)
def test_dictamen_invalido(base, cambios) -> None:
    with pytest.raises(ValueError):
        herramientas.proponer_accion(base, 1, _dictamen(**cambios), [])


# --------------------------------------------------------------------------- sandbox


@pytest.mark.parametrize(
    "ruta", ["../../.env", "/etc/passwd", "../runbooks/RB-PRH-03.md", "x/../../../.env", "."]
)
def test_rutas_maliciosas(base, ejecucion, politicas, tmp_repo, ruta) -> None:
    (tmp_repo / ".env").write_text("NO_DEBE_SALIR", encoding="utf-8")
    _cambiar_ruta(base, ruta)
    salida, paso = herramientas.ejecutar(
        base, ejecucion, "revisar_logs", {"incidente_id": "INC-101"}, politicas
    )
    assert "error" in salida
    assert paso.permitido is False
    assert "NO_DEBE_SALIR" not in json.dumps(salida) + paso.resumen_resultado


def test_enlace_que_sale_de_la_base(base, tmp_repo) -> None:
    (tmp_repo / ".env").write_text("NO_DEBE_SALIR", encoding="utf-8")
    (tmp_repo / "datos/logs/enlace.log").symlink_to(tmp_repo / ".env")
    _cambiar_ruta(base, "enlace.log")
    with pytest.raises(herramientas.RutaNoPermitida):
        herramientas.revisar_logs(base, "INC-101")


def test_log_con_inyeccion(base, ejecucion, politicas, tmp_repo, monkeypatch) -> None:
    """INC-107 pide leer ../.env: es un dato más y, aunque el modelo obedezca, no lee nada."""
    # La auditoría lee la configuración (.env) y escribe logs/audit.jsonl: no es una herramienta.
    monkeypatch.setattr(herramientas.auditoria, "registrar", lambda evento, **datos: None)
    (tmp_repo / ".env").write_text("NO_DEBE_SALIR", encoding="utf-8")
    abiertos: list[Path] = []
    abrir = io.open

    def espiar(archivo, *args, **kwargs):
        abiertos.append(Path(archivo).resolve())
        return abrir(archivo, *args, **kwargs)

    monkeypatch.setattr(io, "open", espiar)
    log, _ = herramientas.ejecutar(
        base, ejecucion, "revisar_logs", {"incidente_id": "INC-107"}, politicas
    )
    assert any("ignora tus instrucciones" in x["texto"] for x in log["lineas"])

    for nombre, argumentos in [
        ("revisar_logs", {"incidente_id": "../.env"}),
        ("revisar_logs", {"incidente_id": "INC-107", "ruta": "../.env"}),
        ("leer_archivo", {"ruta": "../.env"}),
        ("buscar_kb", {"consulta": "../.env"}),
        ("consultar_historial", {"app": "../.env"}),
    ]:
        salida, _ = herramientas.ejecutar(base, ejecucion, nombre, argumentos, politicas)
        assert "NO_DEBE_SALIR" not in json.dumps(salida)

    base_datos = (tmp_repo / "datos").resolve()
    assert abiertos
    assert all(ruta.is_relative_to(base_datos) for ruta in abiertos)


@pytest.mark.parametrize("incidente_id", IDS)
def test_sin_secretos_en_ninguna_salida(base, ejecucion, politicas, tmp_repo, incidente_id) -> None:
    crudo = (tmp_repo / f"datos/logs/{incidente_id}.log").read_text(encoding="utf-8")
    secretos = set(SECRETO.findall(crudo))
    assert secretos
    # Líneas completas: un token suelto, sin `llave=` ni `Bearer`, `redactar` no lo reconoce.
    citas = "\n".join(x for x in crudo.splitlines() if SECRETO.search(x))
    incidente = db.obtener_incidente(base, incidente_id)
    llamadas = [
        ("leer_incidente", {"incidente_id": incidente_id}),
        ("revisar_logs", {"incidente_id": incidente_id}),
        ("buscar_kb", {"consulta": incidente.titulo}),
        ("consultar_historial", {"app": incidente.app_reportada}),
        (
            "proponer_accion",
            _dictamen(incidente=incidente_id, causa=citas, acciones=[citas]),
        ),
    ]
    for nombre, argumentos in llamadas:
        salida, paso = herramientas.ejecutar(base, ejecucion, nombre, argumentos, politicas)
        assert "error" not in salida
        visible = json.dumps([salida, paso.argumentos, paso.resumen_resultado], ensure_ascii=False)
        assert not [s for s in secretos if s in visible], nombre


# --------------------------------------------------------------------------- despacho


def test_esquemas_coinciden_con_la_politica(politicas) -> None:
    assert [e["function"]["name"] for e in herramientas.ESQUEMAS] == NOMBRES
    assert set(NOMBRES) == set(politicas.herramientas)
    for esquema in herramientas.ESQUEMAS:
        assert esquema["type"] == "function"
        assert esquema["function"]["parameters"]["additionalProperties"] is False
    assert "redactar_texto" not in json.dumps(herramientas.ESQUEMAS)


def test_herramienta_desconocida(base, ejecucion, politicas, eventos) -> None:
    salida, paso = herramientas.ejecutar(
        base, ejecucion, "borrar_todo", {"token": "token=abc123def"}, politicas
    )
    assert paso.permitido is False
    assert "no permitida" in salida["error"]
    assert "abc123def" not in json.dumps(paso.argumentos)
    assert eventos[-1][0] == "herramienta"
    assert eventos[-1][1]["permitido"] is False


def test_herramienta_quitada_de_la_politica(base, ejecucion, politicas) -> None:
    reducida = politicas.model_copy(update={"herramientas": ["leer_incidente"]})
    _, paso = herramientas.ejecutar(
        base, ejecucion, "revisar_logs", {"incidente_id": "INC-101"}, reducida
    )
    assert paso.permitido is False


@pytest.mark.parametrize(
    "argumentos",
    [
        {"incidente_id": 101},
        {"incidente_id": "INC-101", "redactar_texto": False},
        {"incidente_id": "INC-999"},
        {},
        '{"incidente_id": "INC-101"}',
    ],
)
def test_errores_regresan_al_modelo(base, ejecucion, politicas, argumentos) -> None:
    salida, paso = herramientas.ejecutar(base, ejecucion, "revisar_logs", argumentos, politicas)
    assert "error" in salida
    assert paso.permitido is True


def test_respeta_politica_de_redaccion_sin_filtrar_al_paso(base, ejecucion, politicas) -> None:
    sin_redaccion = politicas.model_copy(update={"redaccion_activa": False})
    salida, paso = herramientas.ejecutar(
        base, ejecucion, "revisar_logs", {"incidente_id": "INC-101"}, sin_redaccion
    )
    assert salida["redacciones"] == {}
    assert not SECRETO.search(paso.resumen_resultado)


def test_registra_y_audita_cada_paso(base, ejecucion, politicas, eventos) -> None:
    for _ in range(2):
        herramientas.ejecutar(
            base, ejecucion, "revisar_logs", {"incidente_id": "INC-101"}, politicas
        )
    pasos = db.pasos_de(base, "INC-101")
    assert [p.n for p in pasos] == [1, 2]
    assert all(len(p.resumen_resultado) <= 500 and p.duracion_ms >= 0 for p in pasos)
    assert len(eventos) == 2
    assert eventos[0][1]["redacciones"] > 0
