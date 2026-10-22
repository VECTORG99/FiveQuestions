"""Perfiles de viaje (#19 y #20).

- `POST /api/v1/perfiles` crea el perfil y entrega su token una sola vez.
- `GET /api/v1/perfiles/{id}` lee la versión vigente, con P4, solo con el token.
- `PUT /api/v1/perfiles/{id}/respuestas` crea una versión nueva, solo con el token.
"""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from fivequestions.perfil.aplicacion.servicio import (
    AccesoDenegado,
    PerfilNoEncontrado,
    RespuestasInvalidas,
    RespuestasRecibidas,
    ServicioPerfiles,
)
from fivequestions.perfil.dominio.perfil import VersionDePerfil
from fivequestions.shared.errores import DetalleError, ErrorDeApi, RespuestaError
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud

router = APIRouter(prefix="/api/v1/perfiles", tags=["perfil"])

esquema_token = HTTPBearer(
    auto_error=False,
    scheme_name="TokenDePerfil",
    description="Token anónimo que entrega `POST /api/v1/perfiles` una sola vez (ADR-08).",
)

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
    p4: Salud = Field(description="Solo se entrega a quien tiene el token del perfil.")
    alergenos: list[Alergeno]
    p5: Motivo


class PerfilSalida(BaseModel):
    id: UUID
    version: int = Field(description="Cada edición crea una versión nueva y conserva las anteriores.")
    respuestas: RespuestasSalida
    actualizado_en: datetime


class PerfilCreadoSalida(PerfilSalida):
    token: str = Field(
        description=(
            "Token anónimo del perfil. Se entrega solo esta vez: guárdalo para leer o editar el perfil y generar "
            "itinerarios. Se envía como `Authorization: Bearer <token>`."
        )
    )


def _servicio(request: Request) -> ServicioPerfiles:
    servicio: ServicioPerfiles = request.app.state.perfiles
    return servicio


def _token(credenciales: Annotated[HTTPAuthorizationCredentials | None, Security(esquema_token)]) -> str:
    if credenciales is None or not credenciales.credentials:
        raise ErrorDeApi(
            401,
            "token_requerido",
            "Falta el token del perfil de viaje.",
            encabezados={"WWW-Authenticate": "Bearer"},
        )
    return credenciales.credentials


Servicio = Annotated[ServicioPerfiles, Depends(_servicio)]
Token = Annotated[str, Depends(_token)]

ERRORES: dict[int | str, dict[str, Any]] = {
    401: {"model": RespuestaError, "description": "Falta el token del perfil."},
    403: {"model": RespuestaError, "description": "El token no corresponde a este perfil."},
    404: {"model": RespuestaError, "description": "No hay un perfil con ese id."},
}
# Dos 422 distintos: el del cuerpo llega con las respuestas, y el del identificador con la ruta.
ERRORES_ID: dict[int | str, dict[str, Any]] = {
    **ERRORES,
    422: {"model": RespuestaError, "description": "El identificador del perfil no tiene el formato de un UUID."},
}
ERRORES_CUERPO: dict[int | str, dict[str, Any]] = {
    **ERRORES,
    422: {"model": RespuestaError, "description": "Falta una respuesta, sobra una o la alternativa no existe."},
}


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


def _acceso_denegado() -> ErrorDeApi:
    return ErrorDeApi(403, "acceso_denegado", "Ese token no corresponde a este perfil de viaje.")


def _sin_cache(response: Response) -> None:
    """Las respuestas con el token o con P4 no se guardan en cachés intermedios ni del navegador."""
    response.headers["Cache-Control"] = "no-store"


@router.post(
    "",
    status_code=201,
    response_model=PerfilCreadoSalida,
    summary="Crear el perfil con la duración y P1 a P5",
    response_description="El perfil creado, con su versión 1 y su token.",
    description="Responde con el perfil y su token. El token se entrega solo esta vez.",
    operation_id="crear_perfil",
    responses={422: ERRORES_CUERPO[422]},
)
def crear_perfil(entrada: RespuestasEntrada, servicio: Servicio, response: Response) -> PerfilCreadoSalida:
    try:
        creado = servicio.crear(_recibidas(entrada))
    except RespuestasInvalidas as exc:
        raise _invalidas(exc) from None
    _sin_cache(response)
    return PerfilCreadoSalida(**_salida(creado.version).model_dump(), token=creado.token)


@router.get(
    "/{perfil_id}",
    response_model=PerfilSalida,
    summary="Leer el perfil vigente, con P4, solo con su token",
    response_description="La versión vigente del perfil.",
    operation_id="leer_perfil",
    responses=ERRORES_ID,
)
def leer_perfil(perfil_id: UUID, token: Token, servicio: Servicio, response: Response) -> PerfilSalida:
    try:
        version = servicio.consultar(perfil_id, token)
    except PerfilNoEncontrado:
        raise _no_encontrado() from None
    except AccesoDenegado:
        raise _acceso_denegado() from None
    _sin_cache(response)
    return _salida(version)


@router.put(
    "/{perfil_id}/respuestas",
    response_model=PerfilSalida,
    summary="Editar las respuestas: revalida todo y crea una versión nueva",
    response_description="La versión nueva del perfil.",
    operation_id="editar_respuestas",
    responses=ERRORES_CUERPO,
)
def editar_respuestas(
    perfil_id: UUID, entrada: RespuestasEntrada, token: Token, servicio: Servicio, response: Response
) -> PerfilSalida:
    try:
        version = servicio.editar(perfil_id, token, _recibidas(entrada))
    except RespuestasInvalidas as exc:
        raise _invalidas(exc) from None
    except PerfilNoEncontrado:
        raise _no_encontrado() from None
    except AccesoDenegado:
        raise _acceso_denegado() from None
    _sin_cache(response)
    return _salida(version)
