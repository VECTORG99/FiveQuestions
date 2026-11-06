"""Criterios de #38 (ERR-01 y ERR-02): los errores responden en español con el formato común, sin trazas ni datos
del turista (P4 incluida), y llevan el identificador de la solicitud para que soporte la encuentre en los logs."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from fivequestions.main import create_app
from fivequestions.openapi import generar
from fivequestions.shared.configuracion import Configuracion

URL_SIN_SERVIDOR = "postgresql+psycopg://fq@127.0.0.1:1/fq"


@pytest.fixture
def cliente_sin_base() -> Iterator[TestClient]:
    # Ninguno de estos errores llega a la base: la URL apunta a un puerto sin servidor a propósito.
    with TestClient(create_app(Configuracion(database_url=URL_SIN_SERVIDOR)), raise_server_exceptions=False) as c:
        yield c


def _sin_trazas(texto: str) -> None:
    for rastro in ("Traceback", 'File "', '"detail"'):
        assert rastro not in texto


def test_una_ruta_que_no_existe_responde_404_en_espanol_con_el_identificador(cliente_sin_base: TestClient) -> None:
    respuesta = cliente_sin_base.get("/api/v1/no-existe", headers={"X-Request-ID": "soporte-404"})

    assert respuesta.status_code == 404
    assert respuesta.json() == {
        "error": {
            "codigo": "ruta_no_encontrada",
            "mensaje": "No encontramos lo que buscas.",
            "detalles": [],
            "id_solicitud": "soporte-404",
        }
    }
    assert respuesta.headers["x-request-id"] == "soporte-404"
    _sin_trazas(respuesta.text)


def test_un_metodo_no_permitido_responde_405_en_espanol_y_conserva_allow(cliente_sin_base: TestClient) -> None:
    respuesta = cliente_sin_base.delete("/api/v1/cuestionario")

    assert respuesta.status_code == 405
    error = respuesta.json()["error"]
    assert (error["codigo"], error["mensaje"]) == ("metodo_no_permitido", "Esta dirección no admite esa acción.")
    assert error["id_solicitud"] == respuesta.headers["x-request-id"]
    assert "GET" in respuesta.headers["allow"]
    _sin_trazas(respuesta.text)


def test_un_json_roto_responde_422_sobre_el_cuerpo_sin_repetir_p4(cliente_sin_base: TestClient) -> None:
    roto = b'{"p4": "alergia-alimentaria", "alergenos": ["gluten"'
    respuesta = cliente_sin_base.post("/api/v1/perfiles", content=roto, headers={"Content-Type": "application/json"})

    assert respuesta.status_code == 422
    error = respuesta.json()["error"]
    assert (error["codigo"], error["mensaje"]) == ("solicitud_invalida", "Revisa los datos enviados.")
    assert error["detalles"] == [{"campo": "cuerpo", "mensaje": "El cuerpo no es un JSON válido."}]
    assert error["id_solicitud"] == respuesta.headers["x-request-id"]
    for dato in ("gluten", "alergia"):
        assert dato not in respuesta.text
    _sin_trazas(respuesta.text)


def test_un_422_de_validacion_explica_cada_campo_sin_repetir_p4(cliente_sin_base: TestClient) -> None:
    enviado = {"p4": ["alergia-alimentaria"], "alergenos": "gluten", "nota": "alérgico al maní"}

    respuesta = cliente_sin_base.post("/api/v1/perfiles", json=enviado)

    assert respuesta.status_code == 422
    detalles = respuesta.json()["error"]["detalles"]
    assert detalles and all(d["campo"] and d["mensaje"] for d in detalles)
    for dato in ("alergia", "gluten", "maní"):
        assert dato not in respuesta.text
    _sin_trazas(respuesta.text)


def test_un_error_no_controlado_responde_500_en_espanol_sin_trazas_y_con_el_identificador() -> None:
    app = create_app(Configuracion(database_url=URL_SIN_SERVIDOR))

    @app.get("/falla")
    def falla() -> None:
        raise RuntimeError("detalle interno: alergia al " + "glu" + "ten")  # P4 armada aquí, no literal

    with TestClient(app, raise_server_exceptions=False) as cliente:
        respuesta = cliente.get("/falla", headers={"X-Request-ID": "soporte-500"})

    assert respuesta.status_code == 500
    assert respuesta.json() == {
        "error": {
            "codigo": "error_interno",
            "mensaje": "Tuvimos un problema inesperado. Intenta de nuevo en unos minutos.",
            "detalles": [],
            "id_solicitud": "soporte-500",
        }
    }
    for dato in ("detalle interno", "alergia", "gluten"):
        assert dato not in respuesta.text
    _sin_trazas(respuesta.text)


def test_el_500_lleva_cors_para_que_la_web_lea_el_mensaje_y_el_identificador() -> None:
    app = create_app(Configuracion(database_url=URL_SIN_SERVIDOR, api_cors_origins="http://localhost:3000"))

    @app.get("/falla")
    def falla() -> None:
        raise RuntimeError("falla")

    with TestClient(app, raise_server_exceptions=False) as cliente:
        respuesta = cliente.get("/falla", headers={"Origin": "http://localhost:3000"})

    assert respuesta.status_code == 500
    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "X-Request-ID" in respuesta.headers["access-control-expose-headers"]
    assert respuesta.json()["error"]["id_solicitud"] == respuesta.headers["x-request-id"]


def test_los_errores_esperados_tambien_llevan_el_identificador(cliente_sin_base: TestClient) -> None:
    respuesta = cliente_sin_base.get(f"/api/v1/itinerarios/{uuid4()}")  # sin token

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["id_solicitud"] == respuesta.headers["x-request-id"]


def test_el_contrato_documenta_el_identificador_de_solicitud() -> None:
    campo = generar()["components"]["schemas"]["CuerpoError"]["properties"]["id_solicitud"]

    assert "X-Request-ID" in campo["description"]
