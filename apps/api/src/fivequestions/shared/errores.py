"""Formato único de errores de la API (ERR-01): `{"error": {"codigo", "mensaje", "detalles"}}`.

Ningún error repite lo que envió el turista, porque sus respuestas pueden incluir datos de salud (P4).
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class DetalleError(BaseModel):
    campo: str = Field(description="Campo con problemas, por ejemplo `p1` o `alergenos`.")
    mensaje: str = Field(description="Qué corregir, en español y sin repetir el valor enviado.")


class CuerpoError(BaseModel):
    codigo: str = Field(description="Código estable para que la web decida qué mostrar.")
    mensaje: str = Field(description="Mensaje claro para el turista.")
    detalles: list[DetalleError] = Field(default_factory=list)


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


def _campo(ubicacion: tuple[int | str, ...]) -> str:
    partes = [str(p) for p in ubicacion if p not in ("body", "query", "path", "header")]
    return ".".join(partes) or "cuerpo"


def responder(estado: int, cuerpo: CuerpoError, encabezados: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=estado, content=RespuestaError(error=cuerpo).model_dump(), headers=encabezados)


def instalar(app: FastAPI) -> None:
    """Registra los manejadores de errores: los esperados y los de validación de FastAPI, sin eco del input."""

    @app.exception_handler(ErrorDeApi)
    async def _error_de_api(_: Request, exc: ErrorDeApi) -> JSONResponse:
        return responder(exc.estado, exc.cuerpo, exc.encabezados)

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        detalles = [
            DetalleError(
                campo=_campo(tuple(e.get("loc", ()))),
                mensaje=_MENSAJES_DE_VALIDACION.get(str(e.get("type")), "Tiene un formato inválido."),
            )
            for e in exc.errors()
        ]
        cuerpo = CuerpoError(codigo="solicitud_invalida", mensaje="Revisa los datos enviados.", detalles=detalles)
        return responder(422, cuerpo)
