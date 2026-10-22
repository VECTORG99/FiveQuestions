"""Unidades de #21: cada respuesta de P4 se traduce a etiquetas de exclusión deterministas."""

import pytest

from fivequestions.perfil.dominio.exclusiones import EtiquetasDeExclusion, derivar_exclusiones
from fivequestions.perfil.dominio.perfil import DatosDeSalud
from fivequestions.vocabulario import Alergeno, Intensidad, Salud

ALERGIAS = frozenset({Alergeno.GLUTEN, Alergeno.MANI})


@pytest.mark.parametrize(
    ("salud", "alergenos", "esperado"),
    [
        (Salud.NINGUNA, frozenset(), EtiquetasDeExclusion()),
        (Salud.PREFIERO_NO_DECIRLO, frozenset(), EtiquetasDeExclusion()),
        (
            Salud.MOVILIDAD_REDUCIDA,
            frozenset(),
            EtiquetasDeExclusion(solo_accesibles=True, intensidad_maxima=Intensidad.BAJA),
        ),
        (Salud.EVITAR_ESFUERZO_INTENSO, frozenset(), EtiquetasDeExclusion(intensidad_maxima=Intensidad.MEDIA)),
        (Salud.ALERGIA_ALIMENTARIA, ALERGIAS, EtiquetasDeExclusion(alergenos=ALERGIAS)),
    ],
)
def test_cada_respuesta_de_p4_se_traduce_a_sus_etiquetas(
    salud: Salud, alergenos: frozenset[Alergeno], esperado: EtiquetasDeExclusion
) -> None:
    assert derivar_exclusiones(DatosDeSalud(salud, alergenos)) == esperado


def test_todas_las_alternativas_de_p4_tienen_una_regla() -> None:
    reglas = {
        s: derivar_exclusiones(DatosDeSalud(s, ALERGIAS if s is Salud.ALERGIA_ALIMENTARIA else frozenset()))
        for s in Salud
    }

    assert set(reglas) == set(Salud)
