"""El token anónimo del perfil en HTTP (ADR-08): el esquema Bearer y la dependencia que lo exige.

Lo comparten los adaptadores HTTP del perfil y del itinerario, que piden el mismo token.
"""

from typing import Annotated, Any

from fastapi import Depends, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from fivequestions.shared.errores import ErrorDeApi, RespuestaError

esquema_token = HTTPBearer(
    auto_error=False,
    scheme_name="TokenDePerfil",
    description="Token anónimo que entrega `POST /api/v1/perfiles` una sola vez (ADR-08).",
)


def _token(credenciales: Annotated[HTTPAuthorizationCredentials | None, Security(esquema_token)]) -> str:
    if credenciales is None or not credenciales.credentials:
        raise ErrorDeApi(
            401,
            "token_requerido",
            "Falta el token del perfil de viaje.",
            encabezados={"WWW-Authenticate": "Bearer"},
        )
    return credenciales.credentials


Token = Annotated[str, Depends(_token)]

RESPUESTAS_DEL_TOKEN: dict[int | str, dict[str, Any]] = {
    401: {"model": RespuestaError, "description": "Falta el token del perfil."},
    403: {"model": RespuestaError, "description": "El token no corresponde a este perfil."},
}


def sin_cache(response: Response) -> None:
    """Las respuestas con el token o con datos derivados de P4 no quedan en cachés intermedios ni del navegador."""
    response.headers["Cache-Control"] = "no-store"
