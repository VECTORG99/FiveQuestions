"""El plan por día que arma el motor: franjas con hora, costo para el grupo y el «por qué» de cada ítem."""

from dataclasses import dataclass, replace
from enum import StrEnum

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.vocabulario import Alergeno, TipoServicio

# Los tipos que cuentan como «actividad» para una franja del día (RN-5Q-02).
ACTIVIDADES = frozenset({TipoServicio.ACTIVIDAD, TipoServicio.ATRACTIVO})


class Franja(StrEnum):
    MANANA = "manana"
    ALMUERZO = "almuerzo"
    TARDE = "tarde"
    ALOJAMIENTO = "alojamiento"


HORA: dict[Franja, str] = {
    Franja.MANANA: "10:00",
    Franja.ALMUERZO: "13:00",
    Franja.TARDE: "15:30",
    Franja.ALOJAMIENTO: "19:00",
}
TIPOS: dict[Franja, frozenset[TipoServicio]] = {
    Franja.MANANA: ACTIVIDADES,
    Franja.ALMUERZO: frozenset({TipoServicio.GASTRONOMIA}),
    Franja.TARDE: ACTIVIDADES,
    Franja.ALOJAMIENTO: frozenset({TipoServicio.ALOJAMIENTO}),
}


@dataclass(frozen=True, slots=True)
class Item:
    """Un ítem del día. El alojamiento va como un ítem por noche, con el costo de esa noche.

    `pedir_sin` son los alérgenos excluidos que el local ofrece sin ellos: el turista debe pedir esa opción
    (RN-5Q-05). Se deriva de P4, así que no va al LLM ni a los logs, y la persistencia (#30) no lo guarda en claro.
    """

    dia: int
    franja: Franja
    candidato: Candidato
    costo: int
    porque: tuple[str, ...]
    pedir_sin: frozenset[Alergeno] = frozenset()

    @property
    def hora(self) -> str:
        return HORA[self.franja]


@dataclass(frozen=True, slots=True)
class Plan:
    dias: int
    items: tuple[Item, ...]
    avisos: tuple[str, ...] = ()

    @property
    def total(self) -> int:
        return sum(i.costo for i in self.items)

    def del_dia(self, dia: int) -> tuple[Item, ...]:
        return tuple(i for i in self.items if i.dia == dia)

    def sin_datos_de_salud(self) -> "Plan":
        """El mismo plan sin `pedir_sin`, para entregarlo al LLM (HD-FQ-PRIV-001)."""
        return replace(self, items=tuple(replace(i, pedir_sin=frozenset()) for i in self.items))
