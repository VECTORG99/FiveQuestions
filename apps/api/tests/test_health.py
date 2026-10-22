"""Criterio de #7: `/health` responde 200 contra un PostgreSQL real e informa si la base responde."""

import pytest
from fastapi.testclient import TestClient

from fivequestions import __version__
from fivequestions.main import create_app
from fivequestions.shared.configuracion import Configuracion


@pytest.mark.integracion
def test_health_responde_200_con_la_base_conectada(cliente: TestClient) -> None:
    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "base_de_datos": "ok", "version": __version__}


def test_health_informa_503_cuando_la_base_no_responde() -> None:
    # Puerto 1 en localhost: la conexión se rechaza al instante, sin servidor que responda.
    app = create_app(Configuracion(database_url="postgresql+psycopg://fq@127.0.0.1:1/fq"))
    with TestClient(app) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 503
    assert respuesta.json()["base_de_datos"] == "sin_respuesta"
    assert respuesta.json()["estado"] == "degradado"


@pytest.mark.integracion
def test_cors_permite_solo_los_origenes_configurados(cliente: TestClient) -> None:
    permitido = cliente.get("/health", headers={"Origin": "http://localhost:3000"})
    ajeno = cliente.get("/health", headers={"Origin": "https://otro.example"})

    assert permitido.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in ajeno.headers
