"""Perfiles de viaje: `POST /api/v1/perfiles` y `PUT /api/v1/perfiles/{id}/respuestas` (#19)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from fivequestions.perfil.aplicacion.servicio import (
    PerfilNoEncontrado,
    RespuestasInvalidas,
    RespuestasRecibidas,
    ServicioPerfiles,
)
from fivequestions.perfil.dominio.perfil import VersionDePerfil
from fivequestions.shared.errores import DetalleError, ErrorDeApi, RespuestaError
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud

router = APIRouter(prefix="/api/v1/perfiles", tags=["perfil"])

EJEMPLO: dict[str, JsonValue] = {
    "duracion": "2-dias",
    "p1": "dos-personas",
    "p2": "150000-a-400000",
    "p3": "naturaleza",
    "p4": "alergia-alimentaria",
    "alergenos": ["gluten"],
    "p5": "descansar",
    "consentimiento_salud": True,
}


class RespuestasEntrada(BaseModel):
    """Respuestas del turista. Todas son obligatorias; si falta alguna, la API responde 422 y dice cuál."""

    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EJEMPLO]})

    duracion: Duracion | None = Field(default=None, description="Días del viaje.")
    p1: Personas | None = Field(default=None, description="P1: cuántas personas viajan.")
    p2: Presupuesto | None = Field(default=None, description="P2: presupuesto total del grupo, sin el viaje.")
    p3: Categoria | None = Field(default=None, description="P3: qué les gustaría hacer.")
    p4: Salud | None = Field(default=None, description="P4: cuidados de salud. Se guarda cifrada.")
    alergenos: list[Alergeno] = Field(
        default_factory=list, description="Solo con P4 `alergia-alimentaria`: uno o más alérgenos."
    )
    p5: Motivo | None = Field(default=None, description="P5: motivo principal del viaje.")
    consentimiento_salud: bool = Field(
        default=False, description="Casilla de consentimiento de P4. Obligatoria salvo con `prefiero-no-decirlo`."
    )


class RespuestasSalida(BaseModel):
    duracion: Duracion
    p1: Personas
    p2: Presupuesto
    p3: Categoria
    p4: Salud = Field(description="Solo se entrega a quien responde el perfil.")
    alergenos: list[Alergeno]
    p5: Motivo


class PerfilSalida(BaseModel):
    id: UUID
    version: int = Field(description="Cada edición crea una versión nueva y conserva las anteriores.")
    respuestas: RespuestasSalida
    actualizado_en: datetime


def _servicio(request: Request) -> ServicioPerfiles:
    servicio: ServicioPerfiles = request.app.state.perfiles
    return servicio


Servicio = Annotated[ServicioPerfiles, Depends(_servicio)]

RESPUESTA_422 = {"model": RespuestaError, "description": "Falta una respuesta, sobra una o la alternativa no existe."}
RESPUESTA_404 = {"model": RespuestaError, "description": "No hay un perfil con ese id."}


def _recibidas(e: RespuestasEntrada) -> RespuestasRecibidas:
    return RespuestasRecibidas(
        duracion=e.duracion.value if e.duracion else None,
        p1=e.p1.value if e.p1 else None,
        p2=e.p2.value if e.p2 else None,
        p3=e.p3.value if e.p3 else None,
        p4=e.p4.value if e.p4 else None,
        p5=e.p5.value if e.p5 else None,
        alergenos=tuple(a.value for a in e.alergenos),
        consentimiento_salud=e.consentimiento_salud,
    )


def _salida(v: VersionDePerfil) -> PerfilSalida:
    r = v.respuestas
    return PerfilSalida(
        id=v.perfil_id,
        version=v.version,
        actualizado_en=v.creada_en,
        respuestas=RespuestasSalida(
            duracion=r.duracion,
            p1=r.personas,
            p2=r.presupuesto,
            p3=r.actividad,
            p4=r.salud.salud,
            alergenos=sorted(r.salud.alergenos),
            p5=r.motivo,
        ),
    )


def _invalidas(exc: RespuestasInvalidas) -> ErrorDeApi:
    detalles = [DetalleError(campo=e.campo, mensaje=e.mensaje) for e in exc.errores]
    return ErrorDeApi(422, "respuestas_invalidas", "Revisa tus respuestas para continuar.", detalles)


def _no_encontrado() -> ErrorDeApi:
    return ErrorDeApi(404, "perfil_no_encontrado", "No encontramos ese perfil de viaje.")


@router.post(
    "",
    status_code=201,
    response_model=PerfilSalida,
    summary="Crear el perfil con la duración y P1 a P5",
    responses={422: RESPUESTA_422},
)
def crear_perfil(entrada: RespuestasEntrada, servicio: Servicio) -> PerfilSalida:
    try:
        return _salida(servicio.crear(_recibidas(entrada)))
    except RespuestasInvalidas as exc:
        raise _invalidas(exc) from None


@router.put(
    "/{perfil_id}/respuestas",
    response_model=PerfilSalida,
    summary="Editar las respuestas: revalida todo y crea una versión nueva",
    responses={404: RESPUESTA_404, 422: RESPUESTA_422},
)
def editar_respuestas(perfil_id: UUID, entrada: RespuestasEntrada, servicio: Servicio) -> PerfilSalida:
    try:
        return _salida(servicio.editar(perfil_id, _recibidas(entrada)))
    except RespuestasInvalidas as exc:
        raise _invalidas(exc) from None
    except PerfilNoEncontrado:
        raise _no_encontrado() from None
