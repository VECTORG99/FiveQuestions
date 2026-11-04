"""Itinerario guardado (#30): lo que armó el motor, por día, con la hora, el costo y el «por qué» de cada ítem.

No guarda datos de salud (HD-FQ-PRIV-001). Qué opción sin alérgenos pedir se calcula al entregarlo, con las
exclusiones de su versión del perfil. Para eso cada ítem guarda los alérgenos del servicio y las opciones sin
alérgenos que ofrece: son datos del catálogo, no del turista.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from fivequestions.vocabulario import Alergeno, TipoServicio

FRANJAS = ("manana", "almuerzo", "tarde", "alojamiento")


class Estado(StrEnum):
    VIGENTE = "vigente"
    DESACTUALIZADO = "desactualizado"


class Origen(StrEnum):
    HEURISTICO = "heuristico"
    LLM = "llm"


@dataclass(frozen=True, slots=True)
class ServicioDelItem:
    """Copia del servicio al momento de generar: el itinerario no cambia si después cambia el catálogo."""

    id: str
    tipo: TipoServicio
    nombre: str
    zona: str
    descripcion: str
    es_ejemplo: bool
    alergenos: frozenset[Alergeno] = frozenset()
    opciones_sin: frozenset[Alergeno] = frozenset()
    # Del catálogo. Los itinerarios guardados antes de #77 no las tienen: quedan en None, sin inventarlas.
    latitud: float | None = None
    longitud: float | None = None
    fuente: str = ""


@dataclass(frozen=True, slots=True)
class ItemDeItinerario:
    dia: int
    franja: str
    hora: str
    servicio: ServicioDelItem
    costo: int
    porque: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.franja not in FRANJAS or self.dia < 1 or self.costo < 0 or not self.porque:
            raise ValueError("cada ítem va en un día y una franja válidos, con costo y su «por qué»")

    @property
    def puede_pedir_sin(self) -> bool:
        """El servicio ofrece sin alguno de sus alérgenos: hace falta P4 para saber si el turista debe pedirlo."""
        return bool(self.servicio.alergenos & self.servicio.opciones_sin)

    def pedir_sin(self, excluidos: frozenset[Alergeno]) -> frozenset[Alergeno]:
        """Los alérgenos excluidos que el servicio contiene y ofrece sin ellos: hay que pedir esa opción (RN-5Q-05)."""
        return self.servicio.alergenos & self.servicio.opciones_sin & excluidos


@dataclass(frozen=True, slots=True)
class Itinerario:
    id: UUID
    perfil_id: UUID
    perfil_version: int
    estado: Estado
    origen: Origen
    dias: int
    items: tuple[ItemDeItinerario, ...]
    avisos: tuple[str, ...]
    presupuesto: int
    version_motor: str
    version_pesos: str
    version_prompt: str | None
    creado_en: datetime

    def __post_init__(self) -> None:
        # Un ítem fuera de los días del viaje no se mostraría en ningún día, pero igual sumaría al total.
        if self.dias < 1 or any(not 1 <= i.dia <= self.dias for i in self.items):
            raise ValueError("cada ítem del itinerario va en uno de sus días")

    @property
    def costo_total(self) -> int:
        return sum(i.costo for i in self.items)

    def del_dia(self, dia: int) -> tuple[ItemDeItinerario, ...]:
        return tuple(i for i in self.items if i.dia == dia)
