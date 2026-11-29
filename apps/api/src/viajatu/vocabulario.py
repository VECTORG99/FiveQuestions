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


class Duracion(StrEnum):
    """Paso previo, «¿Cuántos días vas a estar en Valdivia?»."""

    UN_DIA = "1-dia"
    DOS_DIAS = "2-dias"
    TRES_DIAS = "3-dias"
    CUATRO_DIAS = "4-dias"
    CINCO_O_MAS_DIAS = "5-o-mas-dias"


class Personas(StrEnum):
    """Alternativas de P1, «¿Cuántas personas viajan?»."""

    SOLO_YO = "solo-yo"
    DOS_PERSONAS = "dos-personas"
    DE_3_A_5 = "de-3-a-5"
    SEIS_O_MAS = "6-o-mas"


class Presupuesto(StrEnum):
    """Alternativas de P2, «¿Cuánto quieren gastar en total?»: todo el grupo, sin el viaje hasta Valdivia."""

    HASTA_150000 = "hasta-150000"
    DE_150000_A_400000 = "150000-a-400000"
    DE_400000_A_800000 = "400000-a-800000"
    MAS_DE_800000 = "mas-de-800000"


class Salud(StrEnum):
    """Alternativas de P4, «¿Alguien del grupo necesita cuidados de salud?». Es un dato sensible: se guarda cifrado."""

    NINGUNA = "ninguna"
    MOVILIDAD_REDUCIDA = "movilidad-reducida"
    EVITAR_ESFUERZO_INTENSO = "evitar-esfuerzo-intenso"
    ALERGIA_ALIMENTARIA = "alergia-alimentaria"
    PREFIERO_NO_DECIRLO = "prefiero-no-decirlo"
