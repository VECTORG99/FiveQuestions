"""Configuración por variables de entorno (nombres en `.env.example`)."""

import re

import pytest

from viajatu.shared.configuracion import Configuracion
from viajatu.shared.db import normalizar_url


def test_lee_las_variables_y_trata_las_vacias_como_no_definidas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://viajatu@db:5432/viajatu")
    monkeypatch.setenv("LOG_LEVEL", "")
    monkeypatch.setenv("API_CORS_ORIGINS", "http://localhost:3000, https://viajatu.example ,")

    config = Configuracion()

    assert config.database_url == "postgresql+psycopg://viajatu@db:5432/viajatu"
    assert config.log_level == "INFO"
    assert config.origenes_cors == ["http://localhost:3000", "https://viajatu.example"]


def test_falta_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="database_url"):
        Configuracion()


@pytest.mark.parametrize(
    ("entrada", "esperada"),
    [
        ("postgresql://viajatu@db/viajatu", "postgresql+psycopg://viajatu@db/viajatu"),
        ("postgres://viajatu@db/viajatu", "postgresql+psycopg://viajatu@db/viajatu"),
        ("postgresql+psycopg://viajatu@db/viajatu", "postgresql+psycopg://viajatu@db/viajatu"),
    ],
)
def test_normaliza_el_driver(entrada: str, esperada: str) -> None:
    assert normalizar_url(entrada) == esperada


def test_log_level_invalido_falla_nombrando_la_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://viajatu@db:5432/viajatu")
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    with pytest.raises(ValueError, match="LOG_LEVEL debe ser DEBUG, INFO, WARNING, ERROR"):
        Configuracion()


def test_log_level_acepta_minusculas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://viajatu@db:5432/viajatu")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    assert Configuracion().log_level == "DEBUG"


def test_el_llm_viene_apagado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://viajatu@db:5432/viajatu")
    monkeypatch.setenv("LLM_ENABLED", "")

    config = Configuracion()

    assert (config.llm_enabled, config.llm_max_cost_usd, config.llm_timeout_seconds) == (False, None, 8.0)


@pytest.mark.parametrize(
    ("variables", "mensaje"),
    [
        ({"LLM_ENABLED": "true"}, "LLM_MAX_COST_USD"),
        ({"LLM_ENABLED": "true", "LLM_MAX_COST_USD": "5"}, "hay que definir LLM_PROVIDER"),
        ({"LLM_ENABLED": "true", "LLM_MAX_COST_USD": "5", "LLM_PROVIDER": "cualquiera"}, "no tiene un adaptador"),
    ],
)
def test_activar_el_llm_sin_tope_o_sin_adaptador_no_arranca(
    monkeypatch: pytest.MonkeyPatch, variables: dict[str, str], mensaje: str
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://viajatu:clave-de-prueba@db:5432/viajatu")
    for nombre, valor in variables.items():
        monkeypatch.setenv(nombre, valor)

    with pytest.raises(ValueError, match=re.escape(mensaje)) as error:
        Configuracion()

    assert "clave-de-prueba" not in str(error.value)  # el error no repite la URL de la base
