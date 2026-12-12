"""Pruebas de las políticas bloqueada y ajustable (F-04)."""

import shutil
from pathlib import Path

import pytest
import yaml

from app.politicas import (
    LLAVES_AJUSTABLES,
    LLAVES_BLOQUEADAS,
    Politicas,
    cargar_politicas,
    guardar_ajustable,
)

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def carpeta(tmp_path: Path) -> Path:
    """Copia de las políticas del repositorio en una carpeta temporal."""
    destino = tmp_path / "politicas"
    destino.mkdir()
    for nombre in ("bloqueada.yaml", "ajustable.yaml"):
        shutil.copy(REPO / "politicas" / nombre, destino / nombre)
    return destino


def _rutas(c: Path) -> tuple[str, str]:
    return str(c / "bloqueada.yaml"), str(c / "ajustable.yaml")


def _editar(ruta: Path, **cambios: object) -> None:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    datos.update(cambios)
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")


def test_politicas_del_repo() -> None:
    """Los YAML versionados cargan con los valores del SDD."""
    p = cargar_politicas(
        str(REPO / "politicas/bloqueada.yaml"), str(REPO / "politicas/ajustable.yaml")
    )
    assert p.host == "127.0.0.1"
    assert p.guardia_activa and p.redaccion_activa
    assert p.rutas_lectura == ["datos/"] and p.rutas_escritura == ["salidas/"]
    assert p.severidades_a_humano == ["Alta"]
    assert "reiniciar producción" in p.acciones_bloqueadas
    assert len(p.herramientas) == 5
    assert (p.umbral_confianza, p.modo, p.max_pasos, p.modelo_activo) == (
        0.7,
        "pasos",
        6,
        "qwen3-4b",
    )


def test_cada_archivo_tiene_solo_sus_llaves() -> None:
    """bloqueada.yaml y ajustable.yaml cubren el modelo Politicas sin traslaparse."""
    b = yaml.safe_load((REPO / "politicas/bloqueada.yaml").read_text(encoding="utf-8"))
    a = yaml.safe_load((REPO / "politicas/ajustable.yaml").read_text(encoding="utf-8"))
    assert set(b) == set(LLAVES_BLOQUEADAS)
    assert set(a) == set(LLAVES_AJUSTABLES)
    assert set(LLAVES_BLOQUEADAS) | set(LLAVES_AJUSTABLES) == set(Politicas.model_fields)


@pytest.mark.parametrize(
    ("llave", "valor"),
    [
        ("host", "0.0.0.0"),
        ("guardia_activa", False),
        ("redaccion_activa", False),
        ("herramientas", ["leer_incidente", "ejecutar_shell"]),
        ("rutas_lectura", ["/"]),
        ("rutas_escritura", ["../"]),
        ("acciones_bloqueadas", []),
        ("severidades_a_humano", []),
    ],
)
def test_ajustable_no_cambia_llaves_bloqueadas(carpeta: Path, llave: str, valor: object) -> None:
    """Ninguna llave bloqueada se puede cambiar desde ajustable.yaml."""
    _editar(carpeta / "ajustable.yaml", **{llave: valor})
    with pytest.raises(ValueError, match="no puede definir"):
        cargar_politicas(*_rutas(carpeta))


def test_bloqueada_no_trae_ajustables(carpeta: Path) -> None:
    """Tampoco al revés: una llave ajustable en bloqueada.yaml se rechaza."""
    _editar(carpeta / "bloqueada.yaml", umbral_confianza=0.5)
    with pytest.raises(ValueError, match="no puede definir"):
        cargar_politicas(*_rutas(carpeta))


@pytest.mark.parametrize("archivo", ["bloqueada.yaml", "ajustable.yaml"])
def test_llave_desconocida(carpeta: Path, archivo: str) -> None:
    """Una llave que no está en el modelo se rechaza."""
    _editar(carpeta / archivo, desactivar_todo=True)
    with pytest.raises(ValueError, match="desconocidas"):
        cargar_politicas(*_rutas(carpeta))


def test_llave_faltante(carpeta: Path) -> None:
    """Si falta una llave, la carga falla."""
    ruta = carpeta / "ajustable.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    del datos["max_pasos"]
    ruta.write_text(yaml.safe_dump(datos), encoding="utf-8")
    with pytest.raises(ValueError, match="no define"):
        cargar_politicas(*_rutas(carpeta))


@pytest.mark.parametrize(
    ("llave", "valor"),
    [
        ("umbral_confianza", 0.49),
        ("umbral_confianza", 0.96),
        ("intervalo_s", 1),
        ("intervalo_s", 61),
        ("lote", 0),
        ("lote", 6),
        ("max_pasos", 0),
        ("max_pasos", 7),
        ("modo", "turbo"),
        ("modelo_activo", "gpt-5"),
        ("umbral_confianza", "alto"),
    ],
)
def test_ajustable_fuera_de_rango(carpeta: Path, llave: str, valor: object) -> None:
    """Los valores fuera de rango se rechazan al cargar."""
    _editar(carpeta / "ajustable.yaml", **{llave: valor})
    with pytest.raises(ValueError):
        cargar_politicas(*_rutas(carpeta))


@pytest.mark.parametrize(
    ("llave", "valor"),
    [
        ("host", "0.0.0.0"),
        ("host", "192.168.1.10"),
        ("herramientas", ["leer_incidente", "ejecutar_shell"]),
        ("herramientas", []),
        ("rutas_lectura", ["/etc/"]),
        ("rutas_lectura", ["datos/../.env"]),
        ("rutas_escritura", ["C:\\salidas"]),
        ("acciones_bloqueadas", ["  "]),
        ("severidades_a_humano", ["Critica"]),
    ],
)
def test_bloqueada_invalida(carpeta: Path, llave: str, valor: object) -> None:
    """La política bloqueada también se valida: host loopback, lista cerrada, rutas seguras."""
    _editar(carpeta / "bloqueada.yaml", **{llave: valor})
    with pytest.raises(ValueError):
        cargar_politicas(*_rutas(carpeta))


@pytest.mark.parametrize("contenido", ["- una\n- lista\n", "texto suelto\n"])
def test_yaml_que_no_es_mapa(carpeta: Path, contenido: str) -> None:
    """Un archivo que no es un mapa de llave: valor se rechaza."""
    (carpeta / "ajustable.yaml").write_text(contenido, encoding="utf-8")
    with pytest.raises(ValueError, match="mapa"):
        cargar_politicas(*_rutas(carpeta))


def test_guardar_ajustable(carpeta: Path) -> None:
    """guardar_ajustable cambia solo lo pedido y deja el archivo cargable."""
    ruta = str(carpeta / "ajustable.yaml")
    p = guardar_ajustable({"umbral_confianza": 0.8, "modo": "intervalos", "lote": 3}, ruta)
    assert (p.umbral_confianza, p.modo, p.lote, p.max_pasos) == (0.8, "intervalos", 3, 6)
    escrito = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    assert set(escrito) == set(LLAVES_AJUSTABLES)
    assert cargar_politicas(*_rutas(carpeta)) == p
    assert len(list(carpeta.iterdir())) == 2  # sin temporales


@pytest.mark.parametrize(
    "cambios",
    [
        {"guardia_activa": False},
        {"redaccion_activa": False},
        {"host": "0.0.0.0"},
        {"umbral_confianza": 0.75, "acciones_bloqueadas": []},
        {"no_existe": 1},
    ],
)
def test_guardar_rechaza_llaves_no_ajustables(carpeta: Path, cambios: dict) -> None:
    """guardar_ajustable escribe solo llaves ajustables y no toca el archivo si rechaza."""
    ruta = carpeta / "ajustable.yaml"
    antes = ruta.read_bytes()
    with pytest.raises(ValueError, match="ajustables"):
        guardar_ajustable(cambios, str(ruta))
    assert ruta.read_bytes() == antes


def test_guardar_rechaza_fuera_de_rango(carpeta: Path) -> None:
    """Un valor fuera de rango no se escribe."""
    ruta = carpeta / "ajustable.yaml"
    antes = ruta.read_bytes()
    with pytest.raises(ValueError):
        guardar_ajustable({"umbral_confianza": 0.3}, str(ruta))
    assert ruta.read_bytes() == antes


def test_guardar_no_acepta_ajustable_contaminado(carpeta: Path) -> None:
    """Si alguien coló una llave bloqueada en el ajustable, guardar tampoco la conserva."""
    _editar(carpeta / "ajustable.yaml", guardia_activa=False)
    with pytest.raises(ValueError, match="no puede definir"):
        guardar_ajustable({"lote": 2}, str(carpeta / "ajustable.yaml"))


def test_guardar_crea_ajustable_completo(carpeta: Path) -> None:
    """Sin ajustable previo, guardar exige todas las llaves."""
    (carpeta / "ajustable.yaml").unlink()
    with pytest.raises(ValueError):
        guardar_ajustable({"lote": 2}, str(carpeta / "ajustable.yaml"))
    completo = {
        "umbral_confianza": 0.7,
        "modo": "piloto",
        "intervalo_s": 10,
        "lote": 2,
        "max_pasos": 4,
        "modelo_activo": "qwen3-1.7b",
    }
    assert guardar_ajustable(completo, str(carpeta / "ajustable.yaml")).modo == "piloto"


def test_modelo_rechaza_campos_extra() -> None:
    """Politicas no acepta campos fuera del contrato."""
    base = cargar_politicas(
        str(REPO / "politicas/bloqueada.yaml"), str(REPO / "politicas/ajustable.yaml")
    ).model_dump()
    with pytest.raises(ValueError):
        Politicas(**base, extra=1)
