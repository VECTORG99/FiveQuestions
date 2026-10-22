"""Vocabulario común (núcleo compartido): los valores que el catálogo, el cuestionario, el perfil y el motor
deben nombrar igual.

Es Python puro, sin dependencias: lo pueden importar los dominios de todos los módulos. Los valores son los
identificadores de las alternativas del prototipo (P3, P4 y P5) y de las etiquetas del catálogo (arc42 §8.1).
"""

from enum import StrEnum


class TipoServicio(StrEnum):
    ACTIVIDAD = "actividad"
    ALOJAMIENTO = "alojamiento"
    GASTRONOMIA = "gastronomia"
    ATRACTIVO = "atractivo"


class Intensidad(StrEnum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"

    @property
    def nivel(self) -> int:
        return {"baja": 1, "media": 2, "alta": 3}[self.value]


class Categoria(StrEnum):
    """Alternativas de P3, «¿Qué les gustaría hacer?»."""

    NATURALEZA = "naturaleza"
    RIO_Y_NAVEGACION = "rio-y-navegacion"
    HISTORIA_Y_CULTURA = "historia-y-cultura"
    COMIDA_Y_CERVEZA = "comida-y-cerveza"


class Motivo(StrEnum):
    """Alternativas de P5, «¿Cuál es el motivo principal del viaje?»."""

    DESCANSAR = "descansar"
    AVENTURA = "aventura"
    FAMILIA_CON_NINOS = "familia-con-ninos"
    ESCAPADA_EN_PAREJA = "escapada-en-pareja"
    TRABAJO_Y_TIEMPO_LIBRE = "trabajo-y-tiempo-libre"


class Alergeno(StrEnum):
    """Alérgenos que el Reglamento Sanitario de los Alimentos obliga a declarar en Chile (#17)."""

    GLUTEN = "gluten"
    CRUSTACEOS_Y_MARISCOS = "crustaceos-y-mariscos"
    HUEVO = "huevo"
    PESCADO = "pescado"
    MANI = "mani"
    SOYA = "soya"
    LECHE = "leche"
    FRUTOS_SECOS = "frutos-secos"
    SULFITOS = "sulfitos"
