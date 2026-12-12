"""Recursos aislados compartidos por las pruebas."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.guardia_red import activar_guardia

activar_guardia()


@pytest.fixture
def con() -> Iterator[sqlite3.Connection]:
    """Abre una base efímera."""
    conexion = sqlite3.connect(":memory:")
    try:
        yield conexion
    finally:
        conexion.close()


@pytest.fixture
def tmp_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Prepara un repositorio temporal con datos vacíos."""
    (tmp_path / "datos").mkdir()
    monkeypatch.chdir(tmp_path)
    return tmp_path
