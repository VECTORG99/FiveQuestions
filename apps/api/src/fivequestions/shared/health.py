"""`GET /health`: estado del servicio y de la conexión a PostgreSQL."""

from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from fivequestions import __version__
from fivequestions.shared.db import base_responde

router = APIRouter(tags=["plataforma"])


class EstadoServicio(BaseModel):
    estado: Literal["ok", "degradado"]
    base_de_datos: Literal["ok", "sin_respuesta"]
    version: str


@router.get(
    "/health",
    summary="Estado del servicio",
    response_description="El servicio y su base de datos responden.",
    response_model=EstadoServicio,
    operation_id="ver_salud",
    responses={503: {"model": EstadoServicio, "description": "La base de datos no responde."}},
)
def health(request: Request, response: Response) -> EstadoServicio:
    if base_responde(request.app.state.engine):
        return EstadoServicio(estado="ok", base_de_datos="ok", version=__version__)
    response.status_code = 503
    return EstadoServicio(estado="degradado", base_de_datos="sin_respuesta", version=__version__)
