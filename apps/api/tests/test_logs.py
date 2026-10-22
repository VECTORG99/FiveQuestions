"""Criterio de #7 (ERR-02): logs estructurados con identificador de solicitud y sin datos de la solicitud."""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from fivequestions.main import create_app
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.logs import FormatoJSON, request_id_valido

URL_SIN_SERVIDOR = "postgresql+psycopg://fq@127.0.0.1:1/fq"


@pytest.fixture
def cliente_sin_base() -> TestClient:
    return TestClient(create_app(Configuracion(database_url=URL_SIN_SERVIDOR)))


def _registros_de_solicitud(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == "fivequestions.solicitud"]


def test_reusa_el_request_id_entrante_y_lo_registra(
    cliente_sin_base: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="fivequestions.solicitud")
    with cliente_sin_base as cliente:
        respuesta = cliente.get("/health?token=no-debe-aparecer", headers={"X-Request-ID": "prueba-123"})

    assert respuesta.headers["x-request-id"] == "prueba-123"
    (registro,) = _registros_de_solicitud(caplog)
    campos = {c: getattr(registro, c) for c in ("request_id", "metodo", "ruta", "estado")}
    assert campos == {"request_id": "prueba-123", "metodo": "GET", "ruta": "/health", "estado": 503}
    linea = FormatoJSON().format(registro)
    assert "no-debe-aparecer" not in linea
    assert json.loads(linea)["request_id"] == "prueba-123"


def test_genera_un_request_id_si_el_entrante_no_es_seguro(cliente_sin_base: TestClient) -> None:
    with cliente_sin_base as cliente:
        respuesta = cliente.get("/health", headers={"X-Request-ID": "malo\tcon espacios"})

    generado = respuesta.headers["x-request-id"]
    assert generado != "malo\tcon espacios"
    assert len(generado) == 32


def test_formato_json_incluye_los_campos_base() -> None:
    registro = logging.LogRecord("fivequestions.x", logging.WARNING, __file__, 1, "hola %s", ("mundo",), None)
    datos = json.loads(FormatoJSON().format(registro))

    assert datos["mensaje"] == "hola mundo"
    assert datos["nivel"] == "WARNING"
    assert {"ts", "logger", "request_id"} <= datos.keys()


@pytest.mark.parametrize("valor", [None, "", "x" * 65, "a b", "ñandú"])
def test_request_id_valido_rechaza_valores_inseguros(valor: str | None) -> None:
    assert request_id_valido(valor) != valor


def test_un_error_no_controlado_responde_500_con_request_id_y_sin_filtrar_el_mensaje(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = create_app(Configuracion(database_url=URL_SIN_SERVIDOR))

    dato = "alergia al " + "glu" + "ten"  # armado aquí: la línea del raise no lo trae literal

    @app.get("/falla")
    def falla() -> None:
        raise RuntimeError(f"dato sensible: {dato}")

    caplog.set_level(logging.INFO)
    with TestClient(app, raise_server_exceptions=False) as cliente:
        respuesta = cliente.get("/falla", headers={"X-Request-ID": "falla-1"})

    assert respuesta.status_code == 500
    assert respuesta.headers["x-request-id"] == "falla-1"
    assert respuesta.json()["error"]["codigo"] == "error_interno"
    assert "gluten" not in respuesta.text
    (error,) = [r for r in caplog.records if r.name == "fivequestions.error"]
    linea = FormatoJSON().format(error)
    datos = json.loads(linea)
    assert datos["request_id"] == "falla-1"
    assert datos["error"]["tipo"] == "RuntimeError"
    assert "gluten" not in linea
    (solicitud,) = _registros_de_solicitud(caplog)
    campos = {c: getattr(solicitud, c) for c in ("estado", "request_id")}
    assert campos == {"estado": 500, "request_id": "falla-1"}
