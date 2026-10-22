"""Etiquetas de exclusión derivadas de P4 (arc42 §8.2, RN-5Q-04 y RN-5Q-05).

El motor recibe estas restricciones y nunca la respuesta de salud. Las reglas son deterministas:

- «Movilidad reducida»: solo servicios accesibles y de intensidad baja.
- «Evitar esfuerzo intenso»: intensidad media como máximo.
- «Alergia alimentaria»: fuera lo que contenga el alérgeno sin ofrecer una opción sin él.
- «No, nadie» y «Prefiero no decirlo»: sin restricciones (decisión provisional de #17).
"""

from dataclasses import dataclass
from typing import assert_never

from fivequestions.perfil.dominio.perfil import DatosDeSalud
from fivequestions.vocabulario import Alergeno, Intensidad, Salud


@dataclass(frozen=True, slots=True)
class EtiquetasDeExclusion:
    solo_accesibles: bool = False
    intensidad_maxima: Intensidad = Intensidad.ALTA
    alergenos: frozenset[Alergeno] = frozenset()


def derivar_exclusiones(salud: DatosDeSalud) -> EtiquetasDeExclusion:
    match salud.salud:
        case Salud.MOVILIDAD_REDUCIDA:
            return EtiquetasDeExclusion(solo_accesibles=True, intensidad_maxima=Intensidad.BAJA)
        case Salud.EVITAR_ESFUERZO_INTENSO:
            return EtiquetasDeExclusion(intensidad_maxima=Intensidad.MEDIA)
        case Salud.ALERGIA_ALIMENTARIA:
            return EtiquetasDeExclusion(alergenos=salud.alergenos)
        case Salud.NINGUNA | Salud.PREFIERO_NO_DECIRLO:
            return EtiquetasDeExclusion()
        case _:
            assert_never(salud.salud)
