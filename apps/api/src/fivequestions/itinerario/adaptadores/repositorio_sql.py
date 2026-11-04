"""Itinerarios sobre PostgreSQL. El contenido va en JSONB: los ítems por día y los avisos, sin datos de salud."""

from typing import Any
from uuid import UUID

from sqlalchemy import Engine, insert, select, update

from fivequestions.itinerario.adaptadores import tablas
from fivequestions.itinerario.dominio.itinerario import Estado, ItemDeItinerario, Itinerario, Origen, ServicioDelItem
from fivequestions.vocabulario import Alergeno, TipoServicio


def _item_a_json(i: ItemDeItinerario) -> dict[str, Any]:
    s = i.servicio
    return {
        "dia": i.dia,
        "franja": i.franja,
        "hora": i.hora,
        "costo": i.costo,
        "porque": list(i.porque),
        "servicio": {
            "id": s.id,
            "tipo": s.tipo.value,
            "nombre": s.nombre,
            "zona": s.zona,
            "descripcion": s.descripcion,
            "es_ejemplo": s.es_ejemplo,
            # Datos del catálogo, no del turista: con ellos se calcula al leer qué pedir sin alérgenos.
            "alergenos": sorted(a.value for a in s.alergenos),
            "opciones_sin": sorted(a.value for a in s.opciones_sin),
            "latitud": s.latitud,
            "longitud": s.longitud,
            "fuente": s.fuente,
        },
    }


def _coordenada(valor: Any) -> float | None:
    return None if valor is None else float(valor)


def _item_desde_json(d: dict[str, Any]) -> ItemDeItinerario:
    s = d["servicio"]
    return ItemDeItinerario(
        dia=int(d["dia"]),
        franja=str(d["franja"]),
        hora=str(d["hora"]),
        costo=int(d["costo"]),
        porque=tuple(str(r) for r in d["porque"]),
        servicio=ServicioDelItem(
            id=str(s["id"]),
            tipo=TipoServicio(s["tipo"]),
            nombre=str(s["nombre"]),
            zona=str(s["zona"]),
            descripcion=str(s["descripcion"]),
            es_ejemplo=bool(s["es_ejemplo"]),
            alergenos=frozenset(Alergeno(a) for a in s["alergenos"]),
            opciones_sin=frozenset(Alergeno(a) for a in s["opciones_sin"]),
            latitud=_coordenada(s.get("latitud")),
            longitud=_coordenada(s.get("longitud")),
            fuente=str(s.get("fuente", "")),
        ),
    )


class RepositorioItinerariosSQL:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def guardar(self, itinerario: Itinerario) -> None:
        it = itinerario
        with self._engine.begin() as conexion:
            conexion.execute(
                insert(tablas.itinerario).values(
                    id=it.id,
                    perfil_id=it.perfil_id,
                    perfil_version=it.perfil_version,
                    estado=it.estado.value,
                    origen=it.origen.value,
                    dias=it.dias,
                    contenido={"items": [_item_a_json(i) for i in it.items], "avisos": list(it.avisos)},
                    costo_total=it.costo_total,
                    presupuesto=it.presupuesto,
                    version_motor=it.version_motor,
                    version_pesos=it.version_pesos,
                    version_prompt=it.version_prompt,
                    creado_en=it.creado_en,
                )
            )

    def obtener(self, itinerario_id: UUID) -> Itinerario | None:
        t = tablas.itinerario
        with self._engine.connect() as conexion:
            f = conexion.execute(select(t).where(t.c.id == itinerario_id)).first()
        if f is None:
            return None
        return Itinerario(
            id=f.id,
            perfil_id=f.perfil_id,
            perfil_version=f.perfil_version,
            estado=Estado(f.estado),
            origen=Origen(f.origen),
            dias=f.dias,
            items=tuple(_item_desde_json(d) for d in f.contenido["items"]),
            avisos=tuple(str(a) for a in f.contenido["avisos"]),
            presupuesto=f.presupuesto,
            version_motor=f.version_motor,
            version_pesos=f.version_pesos,
            version_prompt=f.version_prompt,
            creado_en=f.creado_en,
        )

    def marcar_desactualizados(self, perfil_id: UUID, antes_de: int) -> int:
        t = tablas.itinerario
        consulta = (
            update(t)
            .where(t.c.perfil_id == perfil_id, t.c.perfil_version < antes_de, t.c.estado == Estado.VIGENTE.value)
            .values(estado=Estado.DESACTUALIZADO.value)
        )
        with self._engine.begin() as conexion:
            return conexion.execute(consulta).rowcount
