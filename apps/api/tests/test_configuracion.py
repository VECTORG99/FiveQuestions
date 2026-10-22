"""Configuración por variables de entorno (nombres en `.env.example`)."""

import pytest

from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import normalizar_url


def test_lee_las_variables_y_trata_las_vacias_como_no_definidas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://fq@db:5432/fq")
    monkeypatch.setenv("LOG_LEVEL", "")
    monkeypatch.setenv("API_CORS_ORIGINS", "http://localhost:3000, https://fq.example ,")

    config = Configuracion()

    assert config.database_url == "postgresql+psycopg://fq@db:5432/fq"
    assert config.log_level == "INFO"
    assert config.origenes_cors == ["http://localhost:3000", "https://fq.example"]


def test_falta_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="database_url"):
        Configuracion()


@pytest.mark.parametrize(
    ("entrada", "esperada"),
    [
        ("postgresql://fq@db/fq", "postgresql+psycopg://fq@db/fq"),
        ("postgres://fq@db/fq", "postgresql+psycopg://fq@db/fq"),
        ("postgresql+psycopg://fq@db/fq", "postgresql+psycopg://fq@db/fq"),
    ],
)
def test_normaliza_el_driver(entrada: str, esperada: str) -> None:
    assert normalizar_url(entrada) == esperada


def test_log_level_invalido_falla_nombrando_la_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://fq@db:5432/fq")
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    with pytest.raises(ValueError, match="LOG_LEVEL debe ser DEBUG, INFO, WARNING, ERROR"):
        Configuracion()


def test_log_level_acepta_minusculas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://fq@db:5432/fq")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    assert Configuracion().log_level == "DEBUG"
