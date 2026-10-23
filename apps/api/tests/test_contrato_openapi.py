"""Criterios de #22: `docs/api/openapi.json` describe los endpoints de F3 y la CI falla si la API cambia sin
actualizarlo."""

import json
from pathlib import Path
from typing import Any

import pytest

from fivequestions.openapi import generar, serializar

CONTRATO = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.json"
REGENERAR = "uv run python -m fivequestions.openapi --salida ../../docs/api/openapi.json"


@pytest.fixture(scope="module")
def publicado() -> dict[str, Any]:
    datos: dict[str, Any] = json.loads(CONTRATO.read_text(encoding="utf-8"))
    return datos


def test_el_contrato_publicado_coincide_con_la_api() -> None:
    assert CONTRATO.read_text(encoding="utf-8") == serializar(generar()), (
        f"docs/api/openapi.json no coincide con la API. Regenéralo desde apps/api con: {REGENERAR}"
    )


METODOS = {"get", "post", "put", "delete", "patch", "head", "options"}


def _operaciones(publicado: dict[str, Any]) -> list[dict[str, Any]]:
    return [op for ops in publicado["paths"].values() for metodo, op in ops.items() if metodo in METODOS]


def test_describe_los_endpoints_de_f3(publicado: dict[str, Any]) -> None:
    operaciones = {(ruta, metodo) for ruta, ops in publicado["paths"].items() for metodo in ops if metodo in METODOS}

    assert operaciones >= {
        ("/api/v1/cuestionario", "get"),
        ("/api/v1/perfiles", "post"),
        ("/api/v1/perfiles/{perfil_id}", "get"),
        ("/api/v1/perfiles/{perfil_id}/respuestas", "put"),
    }


def test_describe_los_endpoints_de_f5(publicado: dict[str, Any]) -> None:
    operaciones = {(ruta, metodo) for ruta, ops in publicado["paths"].items() for metodo in ops if metodo in METODOS}

    assert operaciones >= {
        ("/api/v1/perfiles/{perfil_id}/itinerarios", "post"),
        ("/api/v1/itinerarios/{itinerario_id}", "get"),
    }


CON_TOKEN = [
    ("/api/v1/perfiles/{perfil_id}", "get"),
    ("/api/v1/perfiles/{perfil_id}/respuestas", "put"),
    ("/api/v1/perfiles/{perfil_id}/itinerarios", "post"),
    ("/api/v1/itinerarios/{itinerario_id}", "get"),
]


def test_documenta_el_token_y_el_formato_de_errores(publicado: dict[str, Any]) -> None:
    assert publicado["components"]["securitySchemes"]["TokenDePerfil"]["scheme"] == "bearer"
    # Todas las operaciones con token: ninguna se puede quedar sin exigirlo.
    for ruta, metodo in CON_TOKEN:
        op = publicado["paths"][ruta][metodo]
        assert op["security"] == [{"TokenDePerfil": []}]
        assert op["responses"]["401"]["content"]["application/json"]["schema"]["$ref"].endswith("/RespuestaError")


def test_los_422_describen_los_errores_que_si_pueden_ocurrir(publicado: dict[str, Any]) -> None:
    ops = {(ruta, metodo): op for ruta, ops in publicado["paths"].items() for metodo, op in ops.items()}

    # Las que no reciben cuerpo solo fallan con 422 por el identificador, no por las respuestas del turista.
    for clave in [
        ("/api/v1/perfiles/{perfil_id}", "get"),
        ("/api/v1/perfiles/{perfil_id}/itinerarios", "post"),
        ("/api/v1/itinerarios/{itinerario_id}", "get"),
    ]:
        assert "identificador" in ops[clave]["responses"]["422"]["description"]
    for clave in [("/api/v1/perfiles", "post"), ("/api/v1/perfiles/{perfil_id}/respuestas", "put")]:
        assert "Falta una respuesta" in ops[clave]["responses"]["422"]["description"]


def test_todo_el_contrato_esta_en_espanol(publicado: dict[str, Any]) -> None:
    texto = json.dumps(publicado, ensure_ascii=False)

    for ingles in ("Successful Response", "Validation Error", "HTTPValidationError"):
        assert ingles not in texto
    for etiqueta in publicado["tags"]:
        assert etiqueta["description"]
    for op in _operaciones(publicado):
        assert op["summary"] and op["responses"]


def test_el_cuerpo_de_respuestas_no_declara_campos_obligatorios(publicado: dict[str, Any]) -> None:
    # Las respuestas del turista se validan en la API, que responde 422 en español; docs/api/README.md lo explica.
    assert "required" not in publicado["components"]["schemas"]["RespuestasEntrada"]
