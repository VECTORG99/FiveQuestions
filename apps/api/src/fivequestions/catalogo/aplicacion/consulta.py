"""Catálogo: puerto de persistencia y consulta. Es la única puerta de entrada al catálogo para los demás módulos."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from fivequestions.catalogo.dominio.servicio import Destino, ServicioTuristico
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio


class RepositorioCatalogo(Protocol):
    def guardar(self, destinos: Sequence[Destino], servicios: Sequence[ServicioTuristico]) -> None:
        """Inserta o actualiza por id en una sola transacción: o queda todo, o nada.

        No borra: un servicio que deja de venir en la carga se retira a mano, porque el MVP no tiene
        administración del catálogo.
        """

    def servicios_de(self, destino: str) -> list[ServicioTuristico]: ...

    def destinos(self) -> list[Destino]: ...


@dataclass(frozen=True, slots=True)
class ServicioDTO:
    """Lo que otros módulos (el motor) ven de un servicio. Copia inmutable, sin acceso a las tablas."""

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
    fuente: str = ""


@dataclass(frozen=True, slots=True)
class DestinoDTO:
    id: str
    nombre: str


def _a_dto(s: ServicioTuristico) -> ServicioDTO:
    return ServicioDTO(
        id=s.id,
        destino=s.destino,
        tipo=s.tipo,
        nombre=s.nombre,
        descripcion=s.descripcion,
        zona=s.zona,
        latitud=s.latitud,
        longitud=s.longitud,
        precio_por_persona=s.precio_por_persona,
        capacidad_min=s.capacidad_min,
        capacidad_max=s.capacidad_max,
        intensidad=s.intensidad,
        accesible=s.accesible,
        alergenos=s.alergenos,
        opciones_sin=s.opciones_sin,
        categorias=s.categorias,
        motivos=s.motivos,
        es_ejemplo=s.es_ejemplo,
        fuente=s.fuente,
    )


class ConsultarCatalogo:
    """Puerto de lectura del catálogo para el motor (#13)."""

    def __init__(self, repositorio: RepositorioCatalogo) -> None:
        self._repositorio = repositorio

    def servicios_de(self, destino: str) -> list[ServicioDTO]:
        return [_a_dto(s) for s in self._repositorio.servicios_de(destino)]

    def destinos(self) -> list[DestinoDTO]:
        return [DestinoDTO(d.id, d.nombre) for d in self._repositorio.destinos()]
