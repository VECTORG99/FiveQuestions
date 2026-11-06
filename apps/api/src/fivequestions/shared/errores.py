"""Formato único de errores de la API (ERR-01): `{"error": {"codigo", "mensaje", "detalles", "id_solicitud"}}`.

Ningún error repite lo que envió el turista, porque sus respuestas pueden incluir datos de salud (P4). Cada error
lleva el identificador de su solicitud (ERR-02), el mismo de `X-Request-ID`, para que soporte lo encuentre en los logs.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

from fivequestions.shared.logs import request_id_o_ninguno


class DetalleError(BaseModel):
    campo: str = Field(description="Campo con problemas, por ejemplo `p1` o `alergenos`.")
    mensaje: str = Field(description="Qué corregir, en español y sin repetir el valor enviado.")


class CuerpoError(BaseModel):
    codigo: str = Field(description="Código estable para que la web decida qué mostrar.")
    mensaje: str = Field(description="Mensaje claro para el turista.")
    detalles: list[DetalleError] = Field(default_factory=list)
    id_solicitud: str | None = Field(
        default=None,
        description=(
            "Identificador de la solicitud, el mismo de la cabecera `X-Request-ID`. Sirve para que soporte encuentre "
            "el error en los logs; no contiene datos del turista."
        ),
    )


class RespuestaError(BaseModel):
    error: CuerpoError


class ErrorDeApi(Exception):
    """Error esperado que los adaptadores HTTP traducen a una respuesta con el formato común."""

    def __init__(
        self,
        estado: int,
        codigo: str,
        mensaje: str,
        detalles: list[DetalleError] | None = None,
        encabezados: dict[str, str] | None = None,
    ) -> None:
        super().__init__(codigo)  # el texto de la excepción no lleva datos de la solicitud
        self.estado = estado
        self.cuerpo = CuerpoError(codigo=codigo, mensaje=mensaje, detalles=detalles or [])
        self.encabezados = encabezados or {}


_MENSAJES_DE_VALIDACION = {
    "missing": "Falta este dato.",
    "extra_forbidden": "No es un campo de esta solicitud.",
    "json_invalid": "El cuerpo no es un JSON válido.",
    "model_attributes_type": "El cuerpo debe ser un objeto JSON.",
    "uuid_parsing": "No es un identificador válido.",
    "enum": "No es una de las alternativas.",
    "string_type": "Debe ser texto.",
    "list_type": "Debe ser una lista.",
    "bool_type": "Debe ser true o false.",
    "bool_parsing": "Debe ser true o false.",
}


# Errores que Starlette levanta antes de llegar a un endpoint: una ruta que no existe o un método que no admite.
_ERRORES_HTTP: dict[int, tuple[str, str]] = {
    404: ("ruta_no_encontrada", "No encontramos lo que buscas."),
    405: ("metodo_no_permitido", "Esta dirección no admite esa acción."),
}
_ERROR_HTTP_OTRO = ("solicitud_no_procesada", "No pudimos procesar la solicitud.")


def _campo(tipo: str, ubicacion: tuple[int | str, ...]) -> str:
    if tipo == "json_invalid":
        return "cuerpo"  # la ubicación de un JSON roto es la posición del carácter, no un campo
    partes = [str(p) for p in ubicacion if p not in ("body", "query", "path", "header")]
    return ".".join(partes) or "cuerpo"


def responder(estado: int, cuerpo: CuerpoError, encabezados: dict[str, str] | None = None) -> JSONResponse:
    con_id = cuerpo.model_copy(update={"id_solicitud": request_id_o_ninguno()})
    return JSONResponse(status_code=estado, content=RespuestaError(error=con_id).model_dump(), headers=encabezados)


def instalar(app: FastAPI) -> None:
    """Registra los manejadores de errores: los esperados y los de validación de FastAPI, sin eco del input."""

    @app.exception_handler(ErrorDeApi)
    async def _error_de_api(_: Request, exc: ErrorDeApi) -> JSONResponse:
        return responder(exc.estado, exc.cuerpo, exc.encabezados)

    @app.exception_handler(HTTPException)
    async def _http(_: Request, exc: HTTPException) -> JSONResponse:
        codigo, mensaje = _ERRORES_HTTP.get(exc.status_code, _ERROR_HTTP_OTRO)
        return responder(exc.status_code, CuerpoError(codigo=codigo, mensaje=mensaje), dict(exc.headers or {}))

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        detalles = [
            DetalleError(
                campo=_campo(str(e.get("type")), tuple(e.get("loc", ()))),
                mensaje=_MENSAJES_DE_VALIDACION.get(str(e.get("type")), "Tiene un formato inválido."),
            )
            for e in exc.errors()
        ]
        cuerpo = CuerpoError(codigo="solicitud_invalida", mensaje="Revisa los datos enviados.", detalles=detalles)
        return responder(422, cuerpo)
