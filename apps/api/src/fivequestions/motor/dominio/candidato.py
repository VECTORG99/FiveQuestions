"""La vista del motor sobre cada servicio del catálogo. El motor no depende de las clases del módulo catálogo."""

import math
from dataclasses import dataclass

from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

ACTIVIDADES = frozenset({TipoServicio.ACTIVIDAD, TipoServicio.ATRACTIVO})


@dataclass(frozen=True, slots=True)
class Candidato:
    id: str
    tipo: TipoServicio
    nombre: str
    zona: str
    latitud: float
    longitud: float
    precio_por_persona: int
    capacidad_min: int
    capacidad_max: int
    intensidad: Intensidad
    accesible: bool
    alergenos: frozenset[Alergeno] = frozenset()
    opciones_sin: frozenset[Alergeno] = frozenset()
    categorias: frozenset[Categoria] = frozenset()
    motivos: frozenset[Motivo] = frozenset()
    es_ejemplo: bool = False
    descripcion: str = ""

    def costo(self, personas: int, noches: int = 1) -> int:
        """Costo para el grupo. El alojamiento cobra por persona y por noche (RN-5Q-02 y RN-5Q-03)."""
        return self.precio_por_persona * personas * (noches if self.tipo is TipoServicio.ALOJAMIENTO else 1)

    def alergenos_sin_opcion(self, excluidos: frozenset[Alergeno]) -> frozenset[Alergeno]:
        """Los alérgenos excluidos que el servicio contiene sin ofrecer una opción sin ellos (RN-5Q-05)."""
        return (self.alergenos & excluidos) - self.opciones_sin

    def opciones_a_pedir(self, excluidos: frozenset[Alergeno]) -> frozenset[Alergeno]:
        """Los alérgenos excluidos que el servicio contiene y ofrece sin ellos; el itinerario lo indica (RN-5Q-05)."""
        return self.alergenos & excluidos & self.opciones_sin

    def distancia_km(self, otro: "Candidato") -> float:
        """Distancia en línea recta (haversine)."""
        p1, p2 = math.radians(self.latitud), math.radians(otro.latitud)
        dp, dl = p2 - p1, math.radians(otro.longitud - self.longitud)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * 6371.0 * math.asin(math.sqrt(a))
