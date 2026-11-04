"""Criterios de #30 contra PostgreSQL real con la semilla: crear perfil → generar → consultar, con el token.

También: el itinerario se guarda sin datos de salud, qué pedir sin alérgenos se calcula al leerlo con una lectura
de P4 auditada, y los logs no contienen P4.
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update
from sqlalchemy.exc import IntegrityError

from fivequestions.itinerario.adaptadores import tablas as tablas_itinerario
from fivequestions.itinerario.adaptadores.repositorio_sql import RepositorioItinerariosSQL
from fivequestions.itinerario.dominio.itinerario import Estado, ItemDeItinerario, Itinerario, Origen, ServicioDelItem
from fivequestions.perfil.adaptadores import tablas as tablas_perfil
from fivequestions.perfil.adaptadores.auditoria_sql import RegistroDeLecturasSQL
from fivequestions.perfil.aplicacion.puertos import MotivoDeLectura
from fivequestions.shared.logs import FormatoJSON
from fivequestions.vocabulario import Alergeno, Salud, TipoServicio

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
CON_ALERGIA = PERFIL | {"p3": "comida-y-cerveza", "p4": "alergia-alimentaria", "alergenos": ["gluten"]}
TEXTOS_DE_P4 = {s.value for s in Salud} | {a.value for a in Alergeno}
SEMILLA = Path(__file__).resolve().parents[1] / "datos" / "catalogo_valdivia_ejemplo.json"


def _crear(cliente: TestClient, respuestas: dict[str, Any] = PERFIL) -> dict[str, Any]:
    respuesta = cliente.post("/api/v1/perfiles", json=respuestas)
    assert respuesta.status_code == 201, respuesta.text
    cuerpo: dict[str, Any] = respuesta.json()
    return cuerpo


def _bearer(perfil: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {perfil['token']}"}


def _items(itinerario: dict[str, Any]) -> list[dict[str, Any]]:
    return [i for d in itinerario["dias"] for i in d["items"]]


def test_crear_perfil_generar_y_consultar_de_punta_a_punta(cliente_con_semilla: TestClient) -> None:
    perfil = _crear(cliente_con_semilla)

    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    leido = cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil))

    assert generado.status_code == 201, generado.text
    assert leido.status_code == 200
    assert leido.json() == generado.json()
    it = generado.json()
    assert generado.headers["location"] == f"/api/v1/itinerarios/{it['id']}"
    contrato = cast(FastAPI, cliente_con_semilla.app).openapi()
    generar = contrato["paths"]["/api/v1/perfiles/{perfil_id}/itinerarios"]["post"]
    assert "Location" in generar["responses"]["201"]["headers"]  # el contrato declara el encabezado
    assert (it["perfil_id"], it["perfil_version"], it["estado"], it["origen"]) == (
        perfil["id"],
        1,
        "vigente",
        "heuristico",
    )
    assert [d["dia"] for d in it["dias"]] == [1, 2]
    items = _items(it)
    assert items and all(i["porque"] for i in items)  # cada ítem trae su «por qué»
    assert all(i["es_ejemplo"] for i in items)  # la semilla es de ejemplo mientras no haya catálogo real (#12)
    assert it["costo_total"] == sum(i["costo"] for i in items) <= it["presupuesto"] == 400_000
    assert it["version_motor"] and it["version_pesos"] and it["version_prompt"] is None
    assert all(i["pedir_sin"] == [] for i in items)  # sin alergias, no hay nada que pedir sin


def test_cada_item_trae_las_coordenadas_de_su_servicio_en_el_catalogo(cliente_con_semilla: TestClient) -> None:
    catalogo = {s["id"]: s for s in json.loads(SEMILLA.read_text(encoding="utf-8"))["servicios"]}
    perfil = _crear(cliente_con_semilla)
    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))

    leido = cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil)).json()

    items = _items(leido)
    assert items
    for item in items:
        s = item["servicio"]
        assert (s["latitud"], s["longitud"]) == (catalogo[s["id"]]["latitud"], catalogo[s["id"]]["longitud"])


def test_un_itinerario_guardado_sin_coordenadas_se_lee_sin_inventarlas(
    cliente_con_semilla: TestClient, url_con_semilla: str
) -> None:
    perfil = _crear(cliente_con_semilla)
    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    t, itinerario_id = tablas_itinerario.itinerario, UUID(generado.json()["id"])
    engine = create_engine(url_con_semilla)
    try:  # así quedaron los itinerarios guardados antes de #77: sin las claves de coordenadas
        with engine.begin() as conexion:
            contenido = conexion.execute(select(t.c.contenido).where(t.c.id == itinerario_id)).scalar_one()
            for item in contenido["items"]:
                del item["servicio"]["latitud"], item["servicio"]["longitud"]
            conexion.execute(update(t).where(t.c.id == itinerario_id).values(contenido=contenido))
    finally:
        engine.dispose()

    leido = cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil))

    assert leido.status_code == 200
    servicios = [i["servicio"] for i in _items(leido.json())]
    assert servicios and all(s["latitud"] is None and s["longitud"] is None for s in servicios)


def test_sin_token_o_con_uno_ajeno_no_se_genera_ni_se_lee(cliente_con_semilla: TestClient) -> None:
    propio, ajeno = _crear(cliente_con_semilla), _crear(cliente_con_semilla)
    generar = f"/api/v1/perfiles/{propio['id']}/itinerarios"
    it = cliente_con_semilla.post(generar, headers=_bearer(propio)).json()
    leer = f"/api/v1/itinerarios/{it['id']}"

    assert cliente_con_semilla.post(generar).status_code == 401
    assert cliente_con_semilla.get(leer).status_code == 401
    assert cliente_con_semilla.post(generar, headers=_bearer(ajeno)).status_code == 403
    ajena = cliente_con_semilla.get(leer, headers=_bearer(ajeno))
    assert (ajena.status_code, ajena.json()["error"]["codigo"]) == (403, "acceso_denegado")
    assert "items" not in ajena.text
    sin_perfil = cliente_con_semilla.post(f"/api/v1/perfiles/{uuid4()}/itinerarios", headers=_bearer(propio))
    assert (sin_perfil.status_code, sin_perfil.json()["error"]["codigo"]) == (404, "perfil_no_encontrado")
    sin_itinerario = cliente_con_semilla.get(f"/api/v1/itinerarios/{uuid4()}", headers=_bearer(propio))
    assert (sin_itinerario.status_code, sin_itinerario.json()["error"]["codigo"]) == (404, "itinerario_no_encontrado")


def test_con_alergia_se_indica_que_pedir_y_la_base_no_lo_guarda(
    cliente_con_semilla: TestClient, url_con_semilla: str
) -> None:
    perfil = _crear(cliente_con_semilla, CON_ALERGIA)

    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    leido = cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil))

    almuerzos = [i for i in _items(leido.json()) if i["franja"] == "almuerzo"]
    assert almuerzos and all(i["pedir_sin"] == ["gluten"] for i in almuerzos)  # todos los locales tienen gluten
    assert leido.json() == generado.json()
    engine = create_engine(url_con_semilla)
    try:
        t, lecturas = tablas_itinerario.itinerario, tablas_perfil.perfil_lectura_p4
        with engine.connect() as conexion:
            contenido = conexion.execute(select(t.c.contenido).where(t.c.id == UUID(generado.json()["id"]))).scalar()
            motivos = (
                conexion.execute(
                    select(lecturas.c.motivo).where(lecturas.c.perfil_id == UUID(perfil["id"])).order_by(lecturas.c.id)
                )
                .scalars()
                .all()
            )
    finally:
        engine.dispose()
    guardado = json.dumps(contenido, ensure_ascii=False)
    assert "pedir_sin" not in guardado and not any(s.value in guardado for s in Salud)
    assert motivos == ["generar-itinerario", "consultar-itinerario"]  # generar y leer descifran P4, auditado


def test_las_respuestas_del_itinerario_no_se_guardan_en_cache(cliente_con_semilla: TestClient) -> None:
    perfil = _crear(cliente_con_semilla, CON_ALERGIA)

    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    leido = cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil))

    assert generado.headers["cache-control"] == leido.headers["cache-control"] == "no-store"


def test_los_logs_de_generar_y_leer_no_contienen_p4(
    cliente_con_semilla: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    perfil = _crear(cliente_con_semilla, CON_ALERGIA)

    generado = cliente_con_semilla.post(f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers=_bearer(perfil))
    cliente_con_semilla.get(generado.headers["location"], headers=_bearer(perfil))

    lineas = [FormatoJSON().format(r) for r in caplog.records]
    assert sum("itinerarios" in linea for linea in lineas) >= 2
    assert not any(texto in linea for linea in lineas for texto in TEXTOS_DE_P4)


def test_la_auditoria_acepta_cada_motivo_de_lectura(url_con_semilla: str) -> None:
    """compare_metadata no compara los CHECK: un motivo nuevo sin su migración haría fallar esta prueba."""
    engine = create_engine(url_con_semilla)
    try:
        for motivo in MotivoDeLectura:
            RegistroDeLecturasSQL(engine).registrar(uuid4(), 1, motivo)
    finally:
        engine.dispose()


def test_la_base_rechaza_un_itinerario_que_supera_su_presupuesto(url_con_semilla: str) -> None:
    servicio = ServicioDelItem("s", TipoServicio.ACTIVIDAD, "Paseo", "Centro", "", es_ejemplo=True)
    caro = Itinerario(
        id=uuid4(),
        perfil_id=uuid4(),
        perfil_version=1,
        estado=Estado.VIGENTE,
        origen=Origen.HEURISTICO,
        dias=1,
        items=(ItemDeItinerario(1, "manana", "10:00", servicio, 10_001, ("Queda en Centro.",)),),
        avisos=(),
        presupuesto=10_000,
        version_motor="prueba",
        version_pesos="prueba",
        version_prompt=None,
        creado_en=datetime.now(UTC),
    )
    engine = create_engine(url_con_semilla)
    try:
        with pytest.raises(IntegrityError, match="dentro_del_presupuesto"):
            RepositorioItinerariosSQL(engine).guardar(caro)
    finally:
        engine.dispose()
