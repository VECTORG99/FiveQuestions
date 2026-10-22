"""Servicio turístico etiquetado (arc42 §8.1, ADR-07).

El destino es un dato del servicio, no una constante: agregar una ciudad es cargar datos (RNF-05, arc42 §8.6).
"""

from dataclasses import dataclass

from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio


@dataclass(frozen=True, slots=True)
class Destino:
    id: str
    nombre: str


@dataclass(frozen=True, slots=True)
class ServicioTuristico:
    """Un servicio del catálogo con todas las etiquetas que necesitan las reglas duras.

    `precio_por_persona` está en pesos chilenos: por persona y entrada, comida o noche de alojamiento; 0 es sin costo.
    `alergenos` declara lo que el servicio contiene; `opciones_sin`, los alérgenos para los que ofrece opciones seguras.
    """

    id: str
    destino: str
    tipo: TipoServicio
    nombre: str
    descripcion: str
    zona: str
    latitud: float
    longitud: float
    precio_por_persona: int
    capacidad_min: int
    capacidad_max: int
    intensidad: Intensidad
    accesible: bool
    alergenos: frozenset[Alergeno]
    opciones_sin: frozenset[Alergeno]
    categorias: frozenset[Categoria]
    motivos: frozenset[Motivo]
    es_ejemplo: bool
    fuente: str

    def admite_grupo(self, personas: int) -> bool:
        """RN-5Q-03: el grupo completo cabe en el servicio."""
        _exigir_grupo(personas)
        return self.capacidad_min <= personas <= self.capacidad_max

    def apto_para(self, alergeno: Alergeno) -> bool:
        """RN-5Q-05: no contiene el alérgeno, o tiene opciones sin él."""
        return alergeno not in self.alergenos or alergeno in self.opciones_sin

    def costo(self, personas: int, noches: int = 1) -> int:
        """Costo para el grupo (RN-5Q-02 y RN-5Q-03). `noches` solo aplica al alojamiento."""
        _exigir_grupo(personas)
        if noches < 0:
            raise ValueError("las noches no pueden ser negativas")
        unidades = noches if self.tipo is TipoServicio.ALOJAMIENTO else 1
        return self.precio_por_persona * personas * unidades


def _exigir_grupo(personas: int) -> None:
    if personas < 1:
        raise ValueError("un grupo tiene al menos una persona")
