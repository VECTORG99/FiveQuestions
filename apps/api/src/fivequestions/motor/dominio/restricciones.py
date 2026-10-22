"""Etapa 1 del motor (#24): traduce las respuestas a los números y etiquetas que usa el resto del motor.

Las equivalencias son la decisión provisional de #16. Se usa el extremo superior de cada rango, porque es el
único valor que nunca viola el presupuesto ni la capacidad dentro del rango:

- «5+» días planifica 5;
- «Más de $800.000» usa $1.200.000;
- «6 o más» usa 6.

Las noches son los días menos uno. Las restricciones no llevan P4, solo las etiquetas de exclusión que el perfil
ya derivó (#21).
"""

from dataclasses import dataclass

from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Intensidad, Motivo, Personas, Presupuesto

DIAS: dict[Duracion, int] = {
    Duracion.UN_DIA: 1,
    Duracion.DOS_DIAS: 2,
    Duracion.TRES_DIAS: 3,
    Duracion.CUATRO_DIAS: 4,
    Duracion.CINCO_O_MAS_DIAS: 5,
}
PERSONAS: dict[Personas, int] = {
    Personas.SOLO_YO: 1,
    Personas.DOS_PERSONAS: 2,
    Personas.DE_3_A_5: 5,
    Personas.SEIS_O_MAS: 6,
}
PRESUPUESTO: dict[Presupuesto, int] = {
    Presupuesto.HASTA_150000: 150_000,
    Presupuesto.DE_150000_A_400000: 400_000,
    Presupuesto.DE_400000_A_800000: 800_000,
    Presupuesto.MAS_DE_800000: 1_200_000,
}


@dataclass(frozen=True, slots=True)
class Restricciones:
    dias: int
    personas: int
    presupuesto_total: int
    actividad: Categoria
    motivo: Motivo
    solo_accesibles: bool = False
    intensidad_maxima: Intensidad = Intensidad.ALTA
    alergenos_excluidos: frozenset[Alergeno] = frozenset()

    def __post_init__(self) -> None:
        if self.dias < 1 or self.personas < 1 or self.presupuesto_total < 0:
            raise ValueError("se necesita al menos un día, una persona y un presupuesto no negativo")

    @property
    def noches(self) -> int:
        return self.dias - 1


def traducir(
    duracion: Duracion,
    personas: Personas,
    presupuesto: Presupuesto,
    actividad: Categoria,
    motivo: Motivo,
    *,
    solo_accesibles: bool = False,
    intensidad_maxima: Intensidad = Intensidad.ALTA,
    alergenos_excluidos: frozenset[Alergeno] = frozenset(),
) -> Restricciones:
    return Restricciones(
        dias=DIAS[duracion],
        personas=PERSONAS[personas],
        presupuesto_total=PRESUPUESTO[presupuesto],
        actividad=actividad,
        motivo=motivo,
        solo_accesibles=solo_accesibles,
        intensidad_maxima=intensidad_maxima,
        alergenos_excluidos=alergenos_excluidos,
    )
