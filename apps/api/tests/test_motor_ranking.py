"""Criterios de #26: a igual precio gana lo afín, y ordenar no agrega ni quita candidatos."""

from collections import Counter
from dataclasses import replace

from hypothesis import given, settings

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.ranking import PESOS, Pesos, ordenar, puntaje
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.vocabulario import Categoria, Intensidad, Motivo, TipoServicio
from motor_apoyo import catalogos, restricciones

R = Restricciones(
    dias=2, personas=2, presupuesto_total=400_000, actividad=Categoria.NATURALEZA, motivo=Motivo.DESCANSAR
)
BASE = Candidato(
    id="base",
    tipo=TipoServicio.ACTIVIDAD,
    nombre="Actividad",
    zona="Centro",
    latitud=-39.81,
    longitud=-73.24,
    precio_por_persona=10_000,
    capacidad_min=1,
    capacidad_max=20,
    intensidad=Intensidad.BAJA,
    accesible=True,
)


def test_a_igual_precio_gana_la_afin_al_motivo() -> None:
    afin = replace(BASE, id="z-afin", motivos=frozenset({Motivo.DESCANSAR}))
    otra = replace(BASE, id="a-otra", motivos=frozenset({Motivo.AVENTURA}))

    assert [c.id for c in ordenar([otra, afin], R)] == ["z-afin", "a-otra"]


def test_la_actividad_elegida_pesa_mas_que_el_motivo() -> None:
    por_actividad = replace(BASE, id="z-actividad", categorias=frozenset({Categoria.NATURALEZA}))
    por_motivo = replace(BASE, id="a-motivo", motivos=frozenset({Motivo.DESCANSAR}))

    assert puntaje(por_actividad, R) == PESOS.actividad > puntaje(por_motivo, R) == PESOS.motivo
    assert ordenar([por_motivo, por_actividad], R)[0].id == "z-actividad"


def test_a_igual_puntaje_gana_el_mas_barato_y_despues_el_id() -> None:
    caro, barato, gemelo = (
        replace(BASE, id="a", precio_por_persona=9_000),
        replace(BASE, id="c", precio_por_persona=1_000),
        replace(BASE, id="b", precio_por_persona=1_000),
    )

    assert [c.id for c in ordenar([caro, barato, gemelo], R)] == ["b", "c", "a"]


def test_los_pesos_son_configurables_y_tienen_version() -> None:
    solo_motivo = Pesos(version="prueba", actividad=0, motivo=1)
    por_actividad = replace(BASE, id="a", categorias=frozenset({Categoria.NATURALEZA}))
    por_motivo = replace(BASE, id="b", motivos=frozenset({Motivo.DESCANSAR}))

    assert PESOS.version
    assert ordenar([por_actividad, por_motivo], R, solo_motivo)[0].id == "b"


@settings(max_examples=300, deadline=None)
@given(r=restricciones(), catalogo=catalogos())
def test_ordenar_no_agrega_ni_quita_candidatos(r: Restricciones, catalogo: list[Candidato]) -> None:
    ordenados = ordenar(catalogo, r)

    assert Counter(c.id for c in ordenados) == Counter(c.id for c in catalogo)
    assert ordenar(list(reversed(catalogo)), r) == ordenados
