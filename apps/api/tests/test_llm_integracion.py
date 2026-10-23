"""Criterios de #29 contra PostgreSQL real con la semilla: P4 guardada y cifrada no llega al pedido del LLM, la
versión del prompt queda guardada con el itinerario y, con LLM_ENABLED apagado, generar no hace llamadas de red."""

import socket
from typing import Any, cast
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.consulta import ConsultarCatalogo
from fivequestions.itinerario.adaptadores.repositorio_sql import RepositorioItinerariosSQL
from fivequestions.itinerario.aplicacion.servicio import ServicioItinerarios
from fivequestions.itinerario.dominio.itinerario import Origen
from fivequestions.motor.aplicacion.generar import GenerarPlan
from fivequestions.motor.aplicacion.llm import VERSION_PROMPT, LimiteDeGasto, ProponenteLLM
from fivequestions.vocabulario import Alergeno, Salud
from llm_falso import ClienteFalso, repetir_la_referencia

pytestmark = pytest.mark.integracion

PERFIL: dict[str, Any] = {
    "duracion": "2-dias",
    "p1": "dos-personas",
    "p2": "400000-a-800000",
    "p3": "comida-y-cerveza",
    "p5": "escapada-en-pareja",
    "consentimiento_salud": True,
}


def _textos_de_p4(cliente: TestClient, respuestas: dict[str, Any]) -> set[str]:
    """Los textos que ve el turista para su respuesta de P4 y sus alérgenos, además de los identificadores."""
    (p4,) = [p for p in cliente.get("/api/v1/cuestionario").json()["preguntas"] if p["id"] == "p4"]
    (elegida,) = [a for a in p4["alternativas"] if a["id"] == respuestas["p4"]]
    textos = {elegida["texto"], respuestas["p4"], *respuestas.get("alergenos", [])}
    if elegida.get("complemento"):
        alternativas = elegida["complemento"]["alternativas"]
        textos |= {a["texto"] for a in alternativas if a["id"] in respuestas.get("alergenos", [])}
    return {t.lower() for t in textos}


@pytest.mark.parametrize(
    "p4",
    [
        {"p4": "alergia-alimentaria", "alergenos": ["gluten", "leche"]},
        {"p4": "movilidad-reducida"},
        {"p4": "evitar-esfuerzo-intenso"},
    ],
)
def test_p4_no_llega_al_llm_y_la_version_del_prompt_queda_guardada(
    cliente_con_semilla: TestClient, url_con_semilla: str, p4: dict[str, Any]
) -> None:
    respuestas = PERFIL | p4
    perfil = cliente_con_semilla.post("/api/v1/perfiles", json=respuestas).json()
    llm = ClienteFalso(repetir_la_referencia)
    engine = create_engine(url_con_semilla)
    try:
        proponente = ProponenteLLM(llm, tiempo_maximo_s=5.0, gasto=LimiteDeGasto(1.0))
        motor = GenerarPlan(ConsultarCatalogo(RepositorioCatalogoSQL(engine)), proponente=proponente)
        perfiles = cast(Any, cliente_con_semilla.app).state.perfiles
        servicio = ServicioItinerarios(RepositorioItinerariosSQL(engine), perfiles, motor)
        generado = servicio.generar(UUID(perfil["id"]), perfil["token"])
        guardado = RepositorioItinerariosSQL(engine).obtener(generado.itinerario.id)
    finally:
        engine.dispose()

    (pedido,) = llm.pedidos
    texto = (pedido.instrucciones + pedido.datos).lower()
    enums = {s.value.lower() for s in Salud} | {a.value.lower() for a in Alergeno}
    prohibidos = _textos_de_p4(cliente_con_semilla, respuestas) | enums
    assert not [t for t in prohibidos if t in texto]
    assert guardado is not None
    assert (guardado.origen, guardado.version_prompt) == (Origen.LLM, VERSION_PROMPT)
    if "alergenos" in p4:  # el LLM no supo de los alérgenos, pero el itinerario sí indica qué pedir sin ellos
        assert any(Alergeno.GLUTEN in pedir for pedir in generado.pedir_sin)


def test_con_llm_enabled_apagado_generar_no_hace_llamadas_de_red(
    cliente_con_semilla: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Bloquea la red de Python, que es la que usaría un adaptador del LLM. PostgreSQL sigue funcionando porque
    # libpq abre sus conexiones en C, fuera del módulo socket.
    def sin_red(*args: object, **kwargs: object) -> None:
        raise AssertionError("se intentó una llamada de red")

    monkeypatch.setattr(socket.socket, "connect", sin_red)
    monkeypatch.setattr(socket.socket, "connect_ex", sin_red)
    monkeypatch.setattr(socket, "create_connection", sin_red)
    perfil = cliente_con_semilla.post("/api/v1/perfiles", json=PERFIL | {"p4": "ninguna"}).json()

    generado = cliente_con_semilla.post(
        f"/api/v1/perfiles/{perfil['id']}/itinerarios", headers={"Authorization": f"Bearer {perfil['token']}"}
    )

    assert generado.status_code == 201, generado.text
    assert (generado.json()["origen"], generado.json()["version_prompt"]) == ("heuristico", None)
