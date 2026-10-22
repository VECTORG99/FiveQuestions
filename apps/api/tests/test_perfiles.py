"""Criterios de #19: perfiles con validación 422 en español y versionado, contra PostgreSQL real."""

import base64
import os
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import Engine, create_engine, select

from fivequestions.perfil.adaptadores import tablas
from fivequestions.perfil.adaptadores.cifrado import CifradorAESGCM, DatosIlegibles
from fivequestions.perfil.dominio.perfil import DatosDeSalud
from fivequestions.vocabulario import Alergeno, Salud

pytestmark = pytest.mark.integracion

VALIDAS: dict[str, Any] = {
    "duracion": "2-dias",
    "p1": "dos-personas",
    "p2": "150000-a-400000",
    "p3": "naturaleza",
    "p4": "alergia-alimentaria",
    "alergenos": ["gluten"],
    "p5": "descansar",
    "consentimiento_salud": True,
}
ALERGENOS = "«¿A qué alimentos son alérgicos?»"


@pytest.fixture
def engine(url_base: str) -> Iterator[Engine]:
    e = create_engine(url_base)
    yield e
    e.dispose()


def _errores(respuesta: Response) -> list[tuple[str, str]]:
    """Los detalles del 422 tal como llegan, sin colapsar dos errores del mismo campo."""
    assert respuesta.status_code == 422, respuesta.text
    return [(d["campo"], d["mensaje"]) for d in respuesta.json()["error"]["detalles"]]


def _con_token(perfil: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {perfil['token']}"}


def _crear(cliente: TestClient, **cambios: Any) -> dict[str, Any]:
    respuesta = cliente.post("/api/v1/perfiles", json=VALIDAS | cambios)
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def test_crear_un_perfil_devuelve_201_con_la_version_1(cliente: TestClient) -> None:
    cuerpo = _crear(cliente)

    assert UUID(cuerpo["id"]).version == 4
    assert cuerpo["version"] == 1
    assert cuerpo["respuestas"] == {k: v for k, v in VALIDAS.items() if k != "consentimiento_salud"}
    assert len(cuerpo["token"]) >= 43


@pytest.mark.parametrize("pregunta", ["duracion", "p1", "p2", "p3", "p4", "p5"])
def test_faltar_una_respuesta_devuelve_422_en_espanol(cliente: TestClient, pregunta: str) -> None:
    datos = {k: v for k, v in VALIDAS.items() if k != pregunta}
    if pregunta == "p4":
        datos.pop("alergenos")

    errores = _errores(cliente.post("/api/v1/perfiles", json=datos))

    ((campo, mensaje),) = errores
    assert campo == pregunta
    assert mensaje.startswith("Falta la respuesta a «¿")


def test_una_alternativa_inexistente_o_una_pregunta_de_mas_devuelven_422(cliente: TestClient) -> None:
    errores = _errores(cliente.post("/api/v1/perfiles", json=VALIDAS | {"p1": "siete-personas", "p6": "si"}))

    assert sorted(errores) == [("p1", "No es una de las alternativas."), ("p6", "No es un campo de esta solicitud.")]


def test_los_errores_no_repiten_lo_enviado(cliente: TestClient) -> None:
    respuesta = cliente.post("/api/v1/perfiles", json=VALIDAS | {"alergenos": ["gluten", "polen-de-abedul"]})

    assert respuesta.status_code == 422
    assert "polen" not in respuesta.text
    assert "gluten" not in respuesta.text


def test_alergia_exige_alergenos_y_los_alergenos_van_solo_con_alergia(cliente: TestClient) -> None:
    sin_alergenos = _errores(cliente.post("/api/v1/perfiles", json=VALIDAS | {"alergenos": []}))
    con_otra = _errores(cliente.post("/api/v1/perfiles", json=VALIDAS | {"p4": "ninguna"}))

    assert sin_alergenos == [("alergenos", f"Marca al menos una opción de {ALERGENOS}.")]
    assert con_otra == [("alergenos", f"{ALERGENOS} se responde solo con «Alergia alimentaria».")]


def test_p4_exige_consentimiento_salvo_prefiero_no_decirlo(cliente: TestClient) -> None:
    errores = _errores(cliente.post("/api/v1/perfiles", json=VALIDAS | {"consentimiento_salud": False}))

    assert [campo for campo, _ in errores] == ["consentimiento_salud"]
    _crear(cliente, p4="prefiero-no-decirlo", alergenos=[], consentimiento_salud=False)


def test_editar_crea_una_version_nueva_y_conserva_la_anterior(cliente: TestClient, engine: Engine) -> None:
    creado = _crear(cliente)
    cambios = VALIDAS | {"p1": "6-o-mas", "p4": "ninguna", "alergenos": []}

    editado = cliente.put(f"/api/v1/perfiles/{creado['id']}/respuestas", json=cambios, headers=_con_token(creado))

    assert editado.status_code == 200, editado.text
    assert (editado.json()["version"], editado.json()["respuestas"]["p1"]) == (2, "6-o-mas")
    v = tablas.perfil_version
    with engine.connect() as conexion:
        filas = conexion.execute(
            select(v.c.version, v.c.p1).where(v.c.perfil_id == UUID(creado["id"])).order_by(v.c.version)
        ).all()
    assert [tuple(f) for f in filas] == [(1, "dos-personas"), (2, "6-o-mas")]


def test_editar_revalida_todas_las_respuestas(cliente: TestClient) -> None:
    creado = _crear(cliente)
    sin_p5 = {k: v for k, v in VALIDAS.items() if k != "p5"}

    errores = _errores(
        cliente.put(f"/api/v1/perfiles/{creado['id']}/respuestas", json=sin_p5, headers=_con_token(creado))
    )

    assert [campo for campo, _ in errores] == ["p5"]


def test_editar_un_perfil_inexistente_devuelve_404(cliente: TestClient) -> None:
    respuesta = cliente.put(
        "/api/v1/perfiles/00000000-0000-4000-8000-000000000000/respuestas",
        json=VALIDAS,
        headers={"Authorization": "Bearer un-token-cualquiera"},
    )

    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["codigo"] == "perfil_no_encontrado"


def test_p4_solo_se_guarda_cifrada(cliente: TestClient, engine: Engine) -> None:
    creado = _crear(cliente)

    v = tablas.perfil_version
    with engine.connect() as conexion:
        fila = conexion.execute(select(v).where(v.c.perfil_id == UUID(creado["id"]))).one()
    assert not {"p4", "alergenos"} & set(fila._mapping)
    assert b"alergia" not in fila.p4_cifrado
    assert b"gluten" not in fila.p4_cifrado
    contexto = f"perfil:{creado['id']}".encode()  # el dato asociado que usa el servicio
    otra_clave = CifradorAESGCM.desde_entorno(base64.urlsafe_b64encode(os.urandom(32)).decode())
    with pytest.raises(DatosIlegibles):
        otra_clave.descifrar(bytes(fila.p4_cifrado), contexto)
    claro = CifradorAESGCM.desde_entorno(os.environ["P4_ENCRYPTION_KEY"]).descifrar(bytes(fila.p4_cifrado), contexto)
    assert DatosDeSalud.desde_bytes(claro) == DatosDeSalud(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.GLUTEN}))
