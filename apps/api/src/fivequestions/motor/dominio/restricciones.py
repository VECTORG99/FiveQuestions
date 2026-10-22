"""Etapa 1 del motor (#24): traduce las respuestas a los números y etiquetas que usa el resto del motor.

Las equivalencias son la decisión provisional de #16, y cada una se eligió aparte:

- la duración y P1, que son rangos cerrados o abiertos por arriba, toman el extremo superior: «2 días» son 2 días y
  «de 3 a 5 personas» son 5, porque así el grupo nunca queda corto de capacidad;
- P2 toma el tope del rango: «de $150.000 a $400.000» son $400.000, el máximo que el turista dijo que puede gastar;
- «Más de $800.000» no es un rango: es un tope fijo de $1.200.000 que eligió el equipo, y es la única equivalencia
  que puede exceder lo que el turista realmente tiene (#16).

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
