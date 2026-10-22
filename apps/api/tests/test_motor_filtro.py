"""Criterios de #25: el filtrado duro no deja pasar ningún candidato que supere el presupuesto, que quede corto de
capacidad o que tenga una etiqueta excluida, para cualquier perfil generado."""

from dataclasses import replace

import pytest
from hypothesis import given, settings

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.filtro import Exclusion, exclusion, filtrar
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio
from motor_apoyo import candidatos_de_la_semilla, catalogos, restricciones, restricciones_libres

R = Restricciones(dias=2, personas=2, presupuesto_total=100_000, actividad=Categoria.NATURALEZA, motivo=Motivo.AVENTURA)
C = Candidato(
    id="c",
    tipo=TipoServicio.GASTRONOMIA,
    nombre="Almuerzo",
    zona="Centro",
    latitud=-39.81,
    longitud=-73.24,
    precio_por_persona=10_000,
    capacidad_min=1,
    capacidad_max=10,
    intensidad=Intensidad.BAJA,
    accesible=True,
    alergenos=frozenset({Alergeno.GLUTEN, Alergeno.PESCADO}),
    opciones_sin=frozenset({Alergeno.GLUTEN}),
)


@pytest.mark.parametrize(
    ("candidato", "restricciones", "esperada"),
    [
        (C, R, None),
        (replace(C, capacidad_min=3), R, Exclusion.CAPACIDAD),
        (replace(C, capacidad_max=1), R, Exclusion.CAPACIDAD),
        (replace(C, accesible=False), replace(R, solo_accesibles=True), Exclusion.ACCESIBILIDAD),
        (replace(C, intensidad=Intensidad.ALTA), replace(R, intensidad_maxima=Intensidad.MEDIA), Exclusion.INTENSIDAD),
        (C, replace(R, alergenos_excluidos=frozenset({Alergeno.GLUTEN})), None),
        (C, replace(R, alergenos_excluidos=frozenset({Alergeno.PESCADO})), Exclusion.ALERGENOS),
        (replace(C, tipo=TipoServicio.ALOJAMIENTO), replace(R, dias=1), Exclusion.SIN_NOCHES),
        (replace(C, precio_por_persona=50_000), R, None),  # igualdad exacta al tope: cabe
        (replace(C, precio_por_persona=50_001), R, Exclusion.PRESUPUESTO),
        (
            replace(C, tipo=TipoServicio.ALOJAMIENTO, precio_por_persona=30_000),
            replace(R, dias=3),
            Exclusion.PRESUPUESTO,
        ),
    ],
)
def test_cada_restriccion_dura_excluye_lo_que_no_cumple(
    candidato: Candidato, restricciones: Restricciones, esperada: Exclusion | None
) -> None:
    assert exclusion(candidato, restricciones) is esperada


def _cumple(c: Candidato, r: Restricciones) -> bool:
    return (
        c.capacidad_min <= r.personas <= c.capacidad_max
        and c.costo(r.personas, r.noches) <= r.presupuesto_total
        and (c.accesible or not r.solo_accesibles)
        and c.intensidad.nivel <= r.intensidad_maxima.nivel
        and not (c.alergenos & r.alergenos_excluidos) - c.opciones_sin
        and (c.tipo is not TipoServicio.ALOJAMIENTO or r.noches > 0)
    )


@settings(max_examples=400, deadline=None)
@given(r=restricciones() | restricciones_libres(), catalogo=catalogos())
def test_ningun_candidato_que_pasa_el_filtro_viola_una_restriccion(r: Restricciones, catalogo: list[Candidato]) -> None:
    filtrados = filtrar(catalogo, r)

    assert all(_cumple(c, r) for c in filtrados)
    assert [c for c in catalogo if _cumple(c, r)] == filtrados  # tampoco deja fuera algo válido


@settings(max_examples=300, deadline=None)
@given(r=restricciones())
def test_con_la_semilla_tampoco(r: Restricciones) -> None:
    candidatos = candidatos_de_la_semilla()
    filtrados = filtrar(candidatos, r)

    assert all(_cumple(c, r) for c in filtrados)
    assert [c for c in candidatos if _cumple(c, r)] == filtrados  # tampoco pierde servicios aptos
