"""Pruebas de las restricciones de los modelos compartidos."""

import pytest
from pydantic import ValidationError

from app.esquemas import Dictamen, Estado


def test_estado_inicial() -> None:
    """Los nombres de estado son estables."""
    assert Estado.NUEVO == "Nuevo"


@pytest.mark.parametrize("cambios", [{"acciones": []}, {"confianza": 1.1}, {"linea_log": 0}])
def test_dictamen_rechaza_valores_invalidos(cambios: dict) -> None:
    """Las restricciones compartidas rechazan datos inválidos."""
    datos = {
        "incidente": "INC-101",
        "app": "APP-01",
        "severidad": "Media",
        "causa": "sin evidencia",
        "acciones": ["revisar"],
        "confianza": 0.8,
    }
    datos.update(cambios)
    with pytest.raises(ValidationError):
        Dictamen(**datos)
