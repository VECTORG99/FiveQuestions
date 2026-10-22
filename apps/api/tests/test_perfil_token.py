"""Criterios de #20: sin token o con un token ajeno la API rechaza el acceso, y la base no guarda tokens en claro."""

import hashlib
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select

from fivequestions.perfil.adaptadores import tablas

pytestmark = pytest.mark.integracion

VALIDAS: dict[str, Any] = {
    "duracion": "3-dias",
    "p1": "de-3-a-5",
    "p2": "400000-a-800000",
    "p3": "historia-y-cultura",
    "p4": "movilidad-reducida",
    "p5": "familia-con-ninos",
    "consentimiento_salud": True,
}


@pytest.fixture
def engine(url_base: str) -> Iterator[Engine]:
    e = create_engine(url_base)
    yield e
    e.dispose()


def _crear(cliente: TestClient) -> dict[str, Any]:
    respuesta = cliente.post("/api/v1/perfiles", json=VALIDAS)
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_con_su_token_el_dueno_lee_y_edita(cliente: TestClient) -> None:
    perfil = _crear(cliente)

    leido = cliente.get(f"/api/v1/perfiles/{perfil['id']}", headers=_bearer(perfil["token"]))
    editado = cliente.put(
        f"/api/v1/perfiles/{perfil['id']}/respuestas",
        json=VALIDAS | {"p4": "ninguna"},
        headers=_bearer(perfil["token"]),
    )

    assert leido.status_code == 200
    assert leido.json()["respuestas"]["p4"] == "movilidad-reducida"
    assert "token" not in leido.json()
    assert (editado.status_code, editado.json()["version"]) == (200, 2)


@pytest.mark.parametrize("metodo", ["GET", "PUT"])
def test_sin_token_la_api_rechaza_el_acceso(cliente: TestClient, metodo: str) -> None:
    perfil = _crear(cliente)
    ruta = f"/api/v1/perfiles/{perfil['id']}" + ("/respuestas" if metodo == "PUT" else "")

    respuesta = cliente.request(metodo, ruta, json=VALIDAS if metodo == "PUT" else None)

    assert respuesta.status_code == 401
    assert respuesta.headers["www-authenticate"] == "Bearer"
    assert respuesta.json()["error"]["codigo"] == "token_requerido"


@pytest.mark.parametrize("metodo", ["GET", "PUT"])
def test_con_un_token_ajeno_la_api_rechaza_el_acceso(cliente: TestClient, metodo: str) -> None:
    propio, ajeno = _crear(cliente), _crear(cliente)
    ruta = f"/api/v1/perfiles/{propio['id']}" + ("/respuestas" if metodo == "PUT" else "")

    respuesta = cliente.request(
        metodo, ruta, json=VALIDAS | {"p1": "solo-yo"} if metodo == "PUT" else None, headers=_bearer(ajeno["token"])
    )

    assert respuesta.status_code == 403
    assert respuesta.json()["error"]["codigo"] == "acceso_denegado"
    assert "movilidad" not in respuesta.text
    vigente = cliente.get(f"/api/v1/perfiles/{propio['id']}", headers=_bearer(propio["token"])).json()
    assert (vigente["version"], vigente["respuestas"]["p1"]) == (1, "de-3-a-5")


def test_un_perfil_inexistente_responde_404_aun_con_token(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/perfiles/00000000-0000-4000-8000-000000000000", headers=_bearer("x" * 43))

    assert respuesta.status_code == 404


def test_la_base_no_contiene_tokens_en_claro(cliente: TestClient, engine: Engine) -> None:
    perfil = _crear(cliente)
    token = perfil["token"]

    with engine.connect() as conexion:
        fila = conexion.execute(select(tablas.perfil).where(tablas.perfil.c.id == UUID(perfil["id"]))).one()
        versiones = conexion.execute(
            select(tablas.perfil_version).where(tablas.perfil_version.c.perfil_id == UUID(perfil["id"]))
        ).all()

    assert bytes(fila.token_hash) == hashlib.sha256(token.encode()).digest()
    valores = [*fila, *(valor for v in versiones for valor in v)]
    assert not any(token in str(v) or token.encode() in (v if isinstance(v, bytes) else b"") for v in valores)


def test_las_respuestas_con_token_o_p4_no_se_guardan_en_cache(cliente: TestClient) -> None:
    creado = cliente.post("/api/v1/perfiles", json=VALIDAS)
    perfil = creado.json()
    leido = cliente.get(f"/api/v1/perfiles/{perfil['id']}", headers=_bearer(perfil["token"]))
    editado = cliente.put(f"/api/v1/perfiles/{perfil['id']}/respuestas", json=VALIDAS, headers=_bearer(perfil["token"]))

    assert creado.json()["token"] == perfil["token"]  # solo el POST lo entrega, y una sola vez
    for respuesta in (leido, editado):
        assert respuesta.headers["cache-control"] == "no-store"
        assert "token" not in respuesta.json()
