"""Repositorio del catálogo sobre PostgreSQL."""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.dialects.postgresql import insert

from fivequestions.catalogo.adaptadores import tablas
from fivequestions.catalogo.dominio.servicio import Destino, ServicioTuristico
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio


def _fila(s: ServicioTuristico) -> dict[str, Any]:
    return {
        "id": s.id,
        "destino_id": s.destino,
        "tipo": s.tipo.value,
        "nombre": s.nombre,
        "descripcion": s.descripcion,
        "zona": s.zona,
        "latitud": s.latitud,
        "longitud": s.longitud,
        "precio_por_persona": s.precio_por_persona,
        "capacidad_min": s.capacidad_min,
        "capacidad_max": s.capacidad_max,
        "intensidad": s.intensidad.value,
        "accesible": s.accesible,
        "alergenos": sorted(a.value for a in s.alergenos),
        "opciones_sin": sorted(a.value for a in s.opciones_sin),
        "categorias": sorted(c.value for c in s.categorias),
        "motivos": sorted(m.value for m in s.motivos),
        "es_ejemplo": s.es_ejemplo,
        "fuente": s.fuente,
    }


def _servicio(f: Any) -> ServicioTuristico:
    return ServicioTuristico(
        id=f.id,
        destino=f.destino_id,
        tipo=TipoServicio(f.tipo),
        nombre=f.nombre,
        descripcion=f.descripcion,
        zona=f.zona,
        latitud=f.latitud,
        longitud=f.longitud,
        precio_por_persona=f.precio_por_persona,
        capacidad_min=f.capacidad_min,
        capacidad_max=f.capacidad_max,
        intensidad=Intensidad(f.intensidad),
        accesible=f.accesible,
        alergenos=frozenset(Alergeno(a) for a in f.alergenos),
        opciones_sin=frozenset(Alergeno(a) for a in f.opciones_sin),
        categorias=frozenset(Categoria(c) for c in f.categorias),
        motivos=frozenset(Motivo(m) for m in f.motivos),
        es_ejemplo=f.es_ejemplo,
        fuente=f.fuente,
    )


class RepositorioCatalogoSQL:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def guardar(self, destinos: Sequence[Destino], servicios: Sequence[ServicioTuristico]) -> None:
        with self._engine.begin() as conexion:
            if destinos:
                stmt = insert(tablas.destino).values([{"id": d.id, "nombre": d.nombre} for d in destinos])
                conexion.execute(
                    stmt.on_conflict_do_update(index_elements=["id"], set_={"nombre": stmt.excluded.nombre})
                )
            if servicios:
                stmt = insert(tablas.servicio).values([_fila(s) for s in servicios])
                columnas = {c: stmt.excluded[c] for c in _fila(servicios[0]) if c != "id"}
                conexion.execute(
                    stmt.on_conflict_do_update(index_elements=["id"], set_={**columnas, "actualizado_en": func.now()})
                )

    def servicios_de(self, destino: str) -> list[ServicioTuristico]:
        consulta = select(tablas.servicio).where(tablas.servicio.c.destino_id == destino).order_by(tablas.servicio.c.id)
        with self._engine.connect() as conexion:
            return [_servicio(f) for f in conexion.execute(consulta)]

    def destinos(self) -> list[Destino]:
        with self._engine.connect() as conexion:
            filas = conexion.execute(select(tablas.destino).order_by(tablas.destino.c.id))
            return [Destino(f.id, f.nombre) for f in filas]
