"""Criterios de #31 contra PostgreSQL real con la semilla: editar las respuestas deja desactualizado el itinerario
anterior sin borrarlo, el nuevo usa la versión vigente y la edición dice qué preguntas cambiaron."""

import base64
import logging
import os
from dataclasses import replace
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update

from fivequestions.itinerario.adaptadores import tablas as tablas_itinerario
from fivequestions.perfil.adaptadores import tablas as tablas_perfil
from fivequestions.perfil.adaptadores.auditoria_sql import RegistroDeLecturasSQL
from fivequestions.perfil.adaptadores.cifrado import CifradorAESGCM
from fivequestions.perfil.adaptadores.repositorio_sql import RepositorioPerfilesSQL
from fivequestions.perfil.aplicacion.servicio import RespuestasRecibidas, ServicioPerfiles

pytestmark = pytest.mark.integracion

PERFIL: dict[str, Any] = {
    "duracion": "2-dias",
    "p1": "dos-personas",
    "p2": "150000-a-400000",
    "p3": "naturaleza",
    "p4": "ninguna",
    "p5": "descansar",
    "consentimiento_salud": True,
}


def _crear(cliente: TestClient) -> dict[str, Any]:
    respuesta = cliente.post("/api/v1/perfiles", json=PERFIL)
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _bearer(perfil: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {perfil['token']}"}


def _generar(cliente: TestClient, perfil: dict[str, Any]) -> dict[str, Any]:
    respuesta = cliente.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _editar(cliente: TestClient, perfil: dict[str, Any], respuestas: dict[str, Any]) -> dict[str, Any]:
    respuesta = cliente.put(f"/api/v1/perfiles/{perfil['id']}/respuestas", json=respuestas, headers=_bearer(perfil))
    assert respuesta.status_code == 200, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _estado_guardado(url: str, itinerario_id: str) -> str:
    engine = create_engine(url)
    try:
        t = tablas_itinerario.itinerario
        with engine.connect() as conexion:
            return str(conexion.execute(select(t.c.estado).where(t.c.id == UUID(itinerario_id))).scalar_one())
    finally:
        engine.dispose()


def test_editar_deja_desactualizado_el_anterior_y_el_nuevo_usa_la_version_vigente(
    cliente_con_semilla: TestClient, url_con_semilla: str
) -> None:
    perfil = _crear(cliente_con_semilla)
    anterior = _generar(cliente_con_semilla, perfil)

    editado = _editar(cliente_con_semilla, perfil, PERFIL | {"p2": "400000-a-800000"})
    guardado = _estado_guardado(url_con_semilla, anterior["id"])  # antes de leerlo: solo cuenta el aviso
    leido = cliente_con_semilla.get(f"/api/v1/itinerarios/{anterior['id']}", headers=_bearer(perfil)).json()
    nuevo = _generar(cliente_con_semilla, perfil)

    assert (editado["version"], editado["cambios"]) == (2, ["p2"])
    assert guardado == "desactualizado"  # lo marcó el aviso de la edición
    assert (leido["estado"], leido["perfil_version"]) == ("desactualizado", 1)
    assert leido["dias"] == anterior["dias"]  # no se borra ni se rehace: solo queda marcado
    assert (nuevo["estado"], nuevo["perfil_version"], nuevo["presupuesto"]) == ("vigente", 2, 800_000)


def test_si_el_aviso_no_quedo_guardado_la_lectura_igual_lo_marca(
    cliente_con_semilla: TestClient, url_con_semilla: str
) -> None:
    perfil = _crear(cliente_con_semilla)
    anterior = _generar(cliente_con_semilla, perfil)
    _editar(cliente_con_semilla, perfil, PERFIL | {"p3": "historia-y-cultura"})
    engine = create_engine(url_con_semilla)
    try:
        t = tablas_itinerario.itinerario
        with engine.begin() as conexion:  # simula un aviso que no alcanzó a guardarse
            conexion.execute(update(t).where(t.c.id == UUID(anterior["id"])).values(estado="vigente"))
    finally:
        engine.dispose()

    leido = cliente_con_semilla.get(f"/api/v1/itinerarios/{anterior['id']}", headers=_bearer(perfil)).json()

    assert leido["estado"] == "desactualizado"


def test_la_edicion_dice_que_preguntas_cambiaron_y_audita_la_comparacion(
    cliente_con_semilla: TestClient, url_con_semilla: str
) -> None:
    perfil = _crear(cliente_con_semilla)
    con_alergia = PERFIL | {"duracion": "3-dias", "p4": "alergia-alimentaria", "alergenos": ["mani"]}

    igual = _editar(cliente_con_semilla, perfil, PERFIL)
    varias = _editar(cliente_con_semilla, perfil, con_alergia)
    solo_alergenos = _editar(cliente_con_semilla, perfil, con_alergia | {"alergenos": ["mani", "soya"]})

    assert [igual["cambios"], varias["cambios"], solo_alergenos["cambios"]] == [[], ["duracion", "p4"], ["p4"]]
    assert [igual["version"], varias["version"], solo_alergenos["version"]] == [1, 2, 3]  # sin cambios, sin versión
    engine = create_engine(url_con_semilla)
    try:
        t = tablas_perfil.perfil_lectura_p4
        with engine.connect() as conexion:
            lecturas = conexion.execute(
                select(t.c.version, t.c.motivo).where(t.c.perfil_id == UUID(perfil["id"])).order_by(t.c.id)
            ).all()
    finally:
        engine.dispose()
    assert [tuple(f) for f in lecturas] == [
        (1, "comparar-versiones"),
        (1, "comparar-versiones"),
        (2, "comparar-versiones"),
    ]


def test_editar_sin_cambios_no_desactualiza_el_itinerario(cliente_con_semilla: TestClient) -> None:
    perfil = _crear(cliente_con_semilla)
    itinerario = _generar(cliente_con_semilla, perfil)

    editado = _editar(cliente_con_semilla, perfil, PERFIL)
    leido = cliente_con_semilla.get(f"/api/v1/itinerarios/{itinerario['id']}", headers=_bearer(perfil)).json()

    assert (editado["version"], editado["cambios"], leido["estado"]) == (1, [], "vigente")


def test_cambios_usa_los_ids_del_cuestionario(cliente_con_semilla: TestClient) -> None:
    """`cambios` repite los ids del cuestionario sin importarlo (ADR-01): esta prueba evita que se desalineen."""
    contrato = cliente_con_semilla.get("/openapi.json").json()
    preguntas = cliente_con_semilla.get("/api/v1/cuestionario").json()["preguntas"]

    enum = contrato["components"]["schemas"]["PerfilEditadoSalida"]["properties"]["cambios"]["items"]["enum"]

    assert enum == [p["id"] for p in preguntas]


def test_si_un_observador_falla_la_edicion_igual_se_guarda(
    url_con_semilla: str, caplog: pytest.LogCaptureFixture
) -> None:
    def falla(perfil_id: UUID, version: int) -> None:
        raise RuntimeError("sin conexión")

    recibidas = RespuestasRecibidas(
        "2-dias",
        "dos-personas",
        "150000-a-400000",
        "naturaleza",
        "alergia-alimentaria",
        "descansar",
        alergenos=("gluten",),
        consentimiento_salud=True,
    )
    engine = create_engine(url_con_semilla)
    try:
        servicio = ServicioPerfiles(
            RepositorioPerfilesSQL(engine),
            CifradorAESGCM.desde_entorno(base64.urlsafe_b64encode(os.urandom(32)).decode()),
            RegistroDeLecturasSQL(engine),
            al_editar=[falla],
        )
        creado = servicio.crear(recibidas)
        with caplog.at_level(logging.ERROR, logger="fivequestions.perfil"):
            editado = servicio.editar(creado.version.perfil_id, creado.token, replace(recibidas, p5="aventura"))
        vigente = servicio.version_vigente(creado.version.perfil_id, creado.token)
    finally:
        engine.dispose()

    assert editado.version.version == vigente == 2
    assert "observador" in caplog.text
    assert not any(texto in caplog.text for texto in ("alergia", "gluten"))  # el log del fallo no lleva P4
