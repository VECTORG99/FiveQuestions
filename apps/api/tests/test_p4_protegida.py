"""Criterios de #21 contra PostgreSQL real (Q4, HD-FQ-PRIV-001).

- Sin la clave, P4 es ilegible en el 100 % de los registros.
- Los logs de crear, editar y leer un perfil no contienen P4.
- Cada lectura de P4 queda auditada, sin su contenido.
- Al motor llegan etiquetas de exclusión, nunca la respuesta de salud.
"""

import base64
import dataclasses
import json
import logging
import os
from collections.abc import Iterator
from typing import Any, cast
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, inspect, select

from fivequestions.perfil.adaptadores import tablas
from fivequestions.perfil.adaptadores.cifrado import CifradorAESGCM, DatosIlegibles
from fivequestions.perfil.aplicacion.servicio import ServicioPerfiles
from fivequestions.shared.logs import FormatoJSON
from fivequestions.vocabulario import Alergeno, Intensidad, Salud

pytestmark = pytest.mark.integracion

BASE: dict[str, Any] = {
    "duracion": "2-dias",
    "p1": "dos-personas",
    "p2": "150000-a-400000",
    "p3": "naturaleza",
    "p5": "descansar",
    "consentimiento_salud": True,
}
CASOS_P4: list[dict[str, Any]] = [
    {"p4": "ninguna"},
    {"p4": "movilidad-reducida"},
    {"p4": "evitar-esfuerzo-intenso"},
    {"p4": "prefiero-no-decirlo"},
    *({"p4": "alergia-alimentaria", "alergenos": [a.value]} for a in Alergeno),
    {"p4": "alergia-alimentaria", "alergenos": ["gluten", "leche", "crustaceos-y-mariscos"]},
]
TEXTOS_DE_P4 = {s.value for s in Salud} | {a.value for a in Alergeno}


@pytest.fixture
def engine(url_base: str) -> Iterator[Engine]:
    e = create_engine(url_base)
    yield e
    e.dispose()


def _bearer(perfil: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {perfil['token']}"}


def _crear(cliente: TestClient, p4: dict[str, Any]) -> dict[str, Any]:
    respuesta = cliente.post("/api/v1/perfiles", json=BASE | p4)
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _servicio(cliente: TestClient) -> ServicioPerfiles:
    servicio: ServicioPerfiles = cast(Any, cliente.app).state.perfiles  # TestClient.app es la app de FastAPI
    return servicio


def test_q4_sin_la_clave_p4_es_ilegible_en_el_100_por_ciento_de_los_registros(
    cliente: TestClient, engine: Engine
) -> None:
    perfiles = [_crear(cliente, p4) for p4 in CASOS_P4]
    for perfil, p4 in zip(perfiles, reversed(CASOS_P4), strict=True):  # una versión más por perfil
        editado = cliente.put(f"/api/v1/perfiles/{perfil['id']}/respuestas", json=BASE | p4, headers=_bearer(perfil))
        assert editado.status_code == 200

    with engine.connect() as conexion:
        filas = conexion.execute(select(tablas.perfil_version.c.perfil_id, tablas.perfil_version.c.p4_cifrado)).all()
    sin_la_clave = CifradorAESGCM.desde_entorno(base64.urlsafe_b64encode(os.urandom(32)).decode())

    assert len(filas) >= 2 * len(CASOS_P4)
    ilegibles = 0
    for perfil_id, cifrado in filas:
        crudo = bytes(cifrado)
        assert not any(texto.encode() in crudo for texto in TEXTOS_DE_P4)
        with pytest.raises(ValueError):
            json.loads(crudo)
        with pytest.raises(DatosIlegibles):
            sin_la_clave.descifrar(crudo, f"perfil:{perfil_id}".encode())
        ilegibles += 1
    assert ilegibles == len(filas)


def test_ninguna_tabla_guarda_p4_en_claro(engine: Engine) -> None:
    columnas = {
        (tabla, c["name"]) for tabla in inspect(engine).get_table_names() for c in inspect(engine).get_columns(tabla)
    }

    # Las tablas del perfil son las únicas con respuestas del turista; catalogo_servicio.alergenos describe locales.
    sospechosas = {
        (t, c)
        for t, c in columnas
        if t.startswith("perfil") and (c in {"p4", "salud", "alergenos"} or c.startswith("p4"))
    }
    assert sospechosas == {("perfil_version", "p4_cifrado")}


def test_los_logs_de_crear_editar_y_leer_no_contienen_p4(cliente: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    perfil = _crear(cliente, {"p4": "alergia-alimentaria", "alergenos": ["gluten", "leche"]})
    cliente.put(
        f"/api/v1/perfiles/{perfil['id']}/respuestas", json=BASE | {"p4": "movilidad-reducida"}, headers=_bearer(perfil)
    )
    cliente.get(f"/api/v1/perfiles/{perfil['id']}", headers=_bearer(perfil))
    invalida = cliente.post("/api/v1/perfiles", json=BASE | {"p4": "alergia-alimentaria", "alergenos": ["polen"]})

    formato = FormatoJSON()
    lineas = [formato.format(r) for r in caplog.records]
    assert invalida.status_code == 422
    assert sum("/api/v1/perfiles" in linea for linea in lineas) >= 4
    for linea in lineas:
        # Cualquier alternativa de P4 o de alérgenos, más el dato inválido que se rechazó.
        for texto in TEXTOS_DE_P4 | {"polen"}:
            assert texto not in linea


def test_cada_lectura_de_p4_queda_auditada_sin_su_contenido(cliente: TestClient, engine: Engine) -> None:
    perfil = _crear(cliente, {"p4": "evitar-esfuerzo-intenso"})
    cliente.put(
        f"/api/v1/perfiles/{perfil['id']}/respuestas",
        json=BASE | {"p4": "ninguna"},
        headers=_bearer(perfil) | {"X-Request-ID": "auditoria-p4-0"},
    )
    ajeno = _crear(cliente, {"p4": "ninguna"})
    assert cliente.get(f"/api/v1/perfiles/{perfil['id']}", headers=_bearer(ajeno)).status_code == 403

    leido = cliente.get(
        f"/api/v1/perfiles/{perfil['id']}", headers=_bearer(perfil) | {"X-Request-ID": "auditoria-p4-1"}
    )
    _servicio(cliente).para_motor(UUID(perfil["id"]), perfil["token"])

    t = tablas.perfil_lectura_p4
    with engine.connect() as conexion:
        filas = conexion.execute(select(t).where(t.c.perfil_id == UUID(perfil["id"])).order_by(t.c.id)).all()
    assert leido.status_code == 200
    assert [(f.version, f.motivo, f.request_id) for f in filas] == [
        (1, "comparar-versiones", "auditoria-p4-0"),  # editar compara con la versión anterior (#31)
        (2, "consulta-del-dueno", "auditoria-p4-1"),
        (2, "generar-itinerario", None),
    ]
    assert set(t.c.keys()) == {"id", "perfil_id", "version", "motivo", "request_id", "ocurrido_en"}
    assert all(f.ocurrido_en is not None and f.ocurrido_en.tzinfo is not None for f in filas)


@pytest.mark.parametrize(
    ("p4", "accesibles", "intensidad", "alergenos"),
    [
        ({"p4": "movilidad-reducida"}, True, Intensidad.BAJA, set()),
        ({"p4": "evitar-esfuerzo-intenso"}, False, Intensidad.MEDIA, set()),
        ({"p4": "alergia-alimentaria", "alergenos": ["gluten", "mani"]}, False, Intensidad.ALTA, {"gluten", "mani"}),
        ({"p4": "prefiero-no-decirlo", "consentimiento_salud": False}, False, Intensidad.ALTA, set()),
    ],
)
def test_al_motor_llegan_etiquetas_y_no_la_respuesta_de_salud(
    cliente: TestClient, p4: dict[str, Any], accesibles: bool, intensidad: Intensidad, alergenos: set[str]
) -> None:
    perfil = _crear(cliente, p4)

    para_motor = _servicio(cliente).para_motor(UUID(perfil["id"]), perfil["token"])

    assert (para_motor.solo_accesibles, para_motor.intensidad_maxima) == (accesibles, intensidad)
    assert {a.value for a in para_motor.alergenos_excluidos} == alergenos
    assert not {"p4", "salud", "alergenos"} & {f.name for f in dataclasses.fields(para_motor)}
    assert "<reservado>" in repr(para_motor)  # ni en un log ni en una traza se ven los alérgenos
    assert not any(a.value in repr(para_motor) for a in para_motor.alergenos_excluidos)
