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


def test_describe_los_endpoints_de_f3(publicado: dict[str, Any]) -> None:
    operaciones = {(ruta, metodo) for ruta, ops in publicado["paths"].items() for metodo in ops}

    assert operaciones >= {
        ("/api/v1/cuestionario", "get"),
        ("/api/v1/perfiles", "post"),
        ("/api/v1/perfiles/{perfil_id}", "get"),
        ("/api/v1/perfiles/{perfil_id}/respuestas", "put"),
    }


def test_documenta_el_token_y_el_formato_de_errores(publicado: dict[str, Any]) -> None:
    perfiles = publicado["paths"]["/api/v1/perfiles/{perfil_id}"]["get"]

    assert publicado["components"]["securitySchemes"]["TokenDePerfil"]["scheme"] == "bearer"
    assert perfiles["security"] == [{"TokenDePerfil": []}]
    assert perfiles["responses"]["401"]["content"]["application/json"]["schema"]["$ref"].endswith("/RespuestaError")


def test_todo_el_contrato_esta_en_espanol(publicado: dict[str, Any]) -> None:
    texto = json.dumps(publicado, ensure_ascii=False)

    for ingles in ("Successful Response", "Validation Error", "HTTPValidationError"):
        assert ingles not in texto
    for ops in publicado["paths"].values():
        for op in ops.values():
            assert op["summary"] and op["responses"]
