"""Criterios de #24: cada alternativa se traduce a su valor (decisión provisional de #16) y las restricciones no
contienen P4."""

import dataclasses
import json
from uuid import uuid4

import pytest

from fivequestions.motor.aplicacion.traduccion import restricciones_de
from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.perfil.aplicacion.servicio import PerfilParaMotor
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Intensidad, Motivo, Personas, Presupuesto, Salud

BASE = (Personas.DOS_PERSONAS, Presupuesto.DE_150000_A_400000, Categoria.NATURALEZA, Motivo.DESCANSAR)


@pytest.mark.parametrize(
    ("duracion", "dias"),
    [
        (Duracion.UN_DIA, 1),
        (Duracion.DOS_DIAS, 2),
        (Duracion.TRES_DIAS, 3),
        (Duracion.CUATRO_DIAS, 4),
        (Duracion.CINCO_O_MAS_DIAS, 5),
    ],
)
def test_cada_duracion_se_traduce_a_dias_y_noches(duracion: Duracion, dias: int) -> None:
    r = traducir(duracion, *BASE)

    assert (r.dias, r.noches) == (dias, dias - 1)


@pytest.mark.parametrize(
    ("personas", "cantidad"),
    [(Personas.SOLO_YO, 1), (Personas.DOS_PERSONAS, 2), (Personas.DE_3_A_5, 5), (Personas.SEIS_O_MAS, 6)],
)
def test_cada_alternativa_de_p1_se_traduce_a_su_cantidad_de_personas(personas: Personas, cantidad: int) -> None:
    r = traducir(Duracion.DOS_DIAS, personas, Presupuesto.HASTA_150000, Categoria.NATURALEZA, Motivo.AVENTURA)

    assert r.personas == cantidad


@pytest.mark.parametrize(
    ("presupuesto", "tope"),
    [
        (Presupuesto.HASTA_150000, 150_000),
        (Presupuesto.DE_150000_A_400000, 400_000),
        (Presupuesto.DE_400000_A_800000, 800_000),
        (Presupuesto.MAS_DE_800000, 1_200_000),
    ],
)
def test_cada_alternativa_de_p2_es_el_tope_del_grupo(presupuesto: Presupuesto, tope: int) -> None:
    r = traducir(Duracion.DOS_DIAS, Personas.SOLO_YO, presupuesto, Categoria.NATURALEZA, Motivo.AVENTURA)

    assert r.presupuesto_total == tope


@pytest.mark.parametrize("actividad", list(Categoria))
@pytest.mark.parametrize("motivo", list(Motivo))
def test_p3_y_p5_pasan_tal_cual(actividad: Categoria, motivo: Motivo) -> None:
    r = traducir(Duracion.UN_DIA, Personas.SOLO_YO, Presupuesto.HASTA_150000, actividad, motivo)

    assert (r.actividad, r.motivo) == (actividad, motivo)


def test_las_restricciones_no_contienen_p4() -> None:
    perfil = PerfilParaMotor(
        perfil_id=uuid4(),
        version=1,
        duracion=Duracion.TRES_DIAS,
        personas=Personas.SEIS_O_MAS,
        presupuesto=Presupuesto.DE_400000_A_800000,
        actividad=Categoria.COMIDA_Y_CERVEZA,
        motivo=Motivo.FAMILIA_CON_NINOS,
        solo_accesibles=False,
        intensidad_maxima=Intensidad.ALTA,
        alergenos_excluidos=frozenset({Alergeno.GLUTEN}),
    )

    r = restricciones_de(perfil)

    assert r.alergenos_excluidos == {Alergeno.GLUTEN}
    assert not {f.name for f in dataclasses.fields(r)} & {"p4", "salud", "alergenos"}
    assert not any(isinstance(getattr(r, f.name), Salud) for f in dataclasses.fields(r))
    assert all(s.value not in repr(r) for s in Salud)
    # Lo que viaja al LLM es la serialización, no el objeto en memoria: es ahí donde P4 podría colarse.
    serializado = json.dumps(dataclasses.asdict(r), default=list, ensure_ascii=False)
    # `alergenos_excluidos` es una etiqueta derivada que sí lleva el alérgeno: eso no es P4. P4 es la respuesta
    # de salud, y ninguna de sus alternativas aparece en lo que viaja.
    assert not any(s.value in serializado for s in Salud)


def test_no_hay_restricciones_sin_dias_ni_personas() -> None:
    with pytest.raises(ValueError, match="al menos un día"):
        Restricciones(dias=0, personas=1, presupuesto_total=0, actividad=Categoria.NATURALEZA, motivo=Motivo.AVENTURA)
