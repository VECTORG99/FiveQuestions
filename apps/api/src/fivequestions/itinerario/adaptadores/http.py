"""Itinerarios (#30), siempre con el token del perfil.

- `POST /api/v1/perfiles/{id}/itinerarios` genera desde la versión vigente del perfil y lo guarda.
- `GET /api/v1/itinerarios/{id}` devuelve un itinerario guardado.
"""

import re
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from fivequestions.itinerario.aplicacion.servicio import (
    ItinerarioNoEncontrado,
    ItinerarioParaElDueno,
    ServicioItinerarios,
)
from fivequestions.itinerario.dominio.itinerario import ItemDeItinerario
from fivequestions.perfil.aplicacion.servicio import AccesoDenegado, PerfilNoEncontrado
from fivequestions.shared.autenticacion import RESPUESTAS_DEL_TOKEN, Token, sin_cache
from fivequestions.shared.errores import ErrorDeApi, RespuestaError
from fivequestions.vocabulario import Alergeno, TipoServicio

router = APIRouter(prefix="/api/v1", tags=["itinerario"])

_RE_WEB = re.compile(r"Web:\s*(https?://[^\s,]+)")


def _extraer_sitio_web(descripcion: str) -> str | None:
    coincidencia = _RE_WEB.search(descripcion)
    return coincidencia.group(1) if coincidencia else None


class ServicioSalida(BaseModel):
    id: str
    tipo: TipoServicio
    nombre: str
    zona: str
    descripcion: str
    latitud: float | None = None
    longitud: float | None = None
    fuente: str | None = None
    sitio_web: str | None = None


class ItemSalida(BaseModel):
    franja: Literal["manana", "almuerzo", "tarde", "alojamiento"]
    hora: str = Field(examples=["10:00"])
    servicio: ServicioSalida
    costo: int = Field(description="Costo para todo el grupo, en pesos chilenos. El alojamiento va por noche.")
    porque: list[str] = Field(description="Por qué el motor eligió este ítem, a partir de las respuestas.")
    es_ejemplo: bool = Field(description="El servicio viene de la semilla de ejemplo y no de un catálogo real (#12).")
    pedir_sin: list[Alergeno] = Field(
        description="Alérgenos que el local ofrece sin ellos y que hay que pedir así (RN-5Q-05). "
        "Se derivan de P4: solo los recibe quien tiene el token del perfil."
    )


class DiaSalida(BaseModel):
    dia: int
    items: list[ItemSalida] = Field(description="En orden: mañana, almuerzo, tarde y alojamiento de esa noche.")


class ItinerarioSalida(BaseModel):
    id: UUID
    perfil_id: UUID
    perfil_version: int = Field(description="Versión del perfil con que se generó.")
    estado: Literal["vigente", "desactualizado"]
    origen: Literal["heuristico", "llm"] = Field(description="Quién armó el plan; ambos pasan el mismo validador.")
    dias: list[DiaSalida]
    costo_total: int = Field(description="Suma de los ítems para todo el grupo, en pesos chilenos.")
    presupuesto: int = Field(description="Tope del grupo que usó el motor, en pesos chilenos (#16).")
    avisos: list[str] = Field(description="Avisos para el turista, por ejemplo si alguna franja quedó vacía (#43).")
    version_motor: str
    version_pesos: str
    version_prompt: str | None = Field(description="Versión del prompt, si participó el LLM (#29).")
    creado_en: datetime


def _servicio(request: Request) -> ServicioItinerarios:
    servicio: ServicioItinerarios = request.app.state.itinerarios
    return servicio


Servicio = Annotated[ServicioItinerarios, Depends(_servicio)]


def _errores(recurso: str) -> dict[int | str, dict[str, Any]]:
    return {
        **RESPUESTAS_DEL_TOKEN,
        404: {"model": RespuestaError, "description": f"No hay un {recurso} con ese id."},
        422: {
            "model": RespuestaError,
            "description": f"El identificador del {recurso} no tiene el formato de un UUID.",
        },
    }


def _item(i: ItemDeItinerario, pedir_sin: frozenset[Alergeno]) -> ItemSalida:
    s = i.servicio
    return ItemSalida(
        franja=i.franja,  # el dominio solo admite las franjas del Literal
        hora=i.hora,
        servicio=ServicioSalida(
            id=s.id,
            tipo=s.tipo,
            nombre=s.nombre,
            zona=s.zona,
            descripcion=s.descripcion,
            latitud=s.latitud,
            longitud=s.longitud,
            fuente=s.fuente or None,
            sitio_web=_extraer_sitio_web(s.descripcion),
        ),
        costo=i.costo,
        porque=list(i.porque),
        es_ejemplo=s.es_ejemplo,
        pedir_sin=sorted(pedir_sin),
    )


def _salida(g: ItinerarioParaElDueno) -> ItinerarioSalida:
    it = g.itinerario
    por_item = dict(zip(it.items, g.pedir_sin, strict=True))
    return ItinerarioSalida(
        id=it.id,
        perfil_id=it.perfil_id,
        perfil_version=it.perfil_version,
        estado=it.estado.value,
        origen=it.origen.value,
        dias=[
            DiaSalida(dia=dia, items=[_item(i, por_item[i]) for i in it.del_dia(dia)]) for dia in range(1, it.dias + 1)
        ],
        costo_total=it.costo_total,
        presupuesto=it.presupuesto,
        avisos=list(it.avisos),
        version_motor=it.version_motor,
        version_pesos=it.version_pesos,
        version_prompt=it.version_prompt,
        creado_en=it.creado_en,
    )


@router.post(
    "/perfiles/{perfil_id}/itinerarios",
    status_code=201,
    response_model=ItinerarioSalida,
    summary="Generar un itinerario desde la versión vigente del perfil",
    response_description="El itinerario generado y guardado, con su ruta en `Location`.",
    description="La generación es síncrona (ADR-05): la respuesta ya trae el itinerario completo y su id.",
    operation_id="generar_itinerario",
    responses={
        201: {
            "headers": {
                "Location": {
                    "description": "Ruta del itinerario creado, `/api/v1/itinerarios/{id}`.",
                    "schema": {"type": "string"},
                }
            }
        },
        **_errores("perfil"),
    },
)
def generar_itinerario(perfil_id: UUID, token: Token, servicio: Servicio, response: Response) -> ItinerarioSalida:
    try:
        generado = servicio.generar(perfil_id, token)
    except PerfilNoEncontrado:
        raise ErrorDeApi(404, "perfil_no_encontrado", "No encontramos ese perfil de viaje.") from None
    except AccesoDenegado:
        raise ErrorDeApi(403, "acceso_denegado", "Ese token no corresponde a este perfil de viaje.") from None
    sin_cache(response)
    response.headers["Location"] = f"/api/v1/itinerarios/{generado.itinerario.id}"
    return _salida(generado)


@router.get(
    "/itinerarios/{itinerario_id}",
    response_model=ItinerarioSalida,
    summary="Leer un itinerario, solo con el token de su perfil",
    response_description="El itinerario guardado, con el «por qué» de cada ítem.",
    description="El estado se calcula al leer: queda `desactualizado` si el perfil ya tiene una versión más nueva, "
    "aunque el aviso de la edición no haya alcanzado a guardarse.",
    operation_id="leer_itinerario",
    responses=_errores("itinerario"),
)
def leer_itinerario(itinerario_id: UUID, token: Token, servicio: Servicio, response: Response) -> ItinerarioSalida:
    try:
        consultado = servicio.consultar(itinerario_id, token)
    except (ItinerarioNoEncontrado, PerfilNoEncontrado):
        raise ErrorDeApi(404, "itinerario_no_encontrado", "No encontramos ese itinerario.") from None
    except AccesoDenegado:
        raise ErrorDeApi(403, "acceso_denegado", "Ese token no corresponde al perfil de este itinerario.") from None
    sin_cache(response)
    return _salida(consultado)
