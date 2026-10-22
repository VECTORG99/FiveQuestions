"""`GET /api/v1/cuestionario`: la duración y las preguntas P1 a P5 con sus alternativas (#18)."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from fivequestions.cuestionario.aplicacion.consulta import obtener_cuestionario
from fivequestions.cuestionario.dominio.modelo import Alternativa, Complemento, Pregunta

router = APIRouter(prefix="/api/v1", tags=["cuestionario"])


class OpcionSalida(BaseModel):
    id: str = Field(description="Identificador estable de la alternativa: es lo que se envía al crear el perfil.")
    texto: str = Field(description="Texto principal, tal como lo ve el turista.")
    detalle: str | None = Field(default=None, description="Texto secundario, si la alternativa lo tiene.")


class ComplementoSalida(BaseModel):
    id: str = Field(description="Nombre del campo con que se envía la selección.", examples=["alergenos"])
    titulo: str
    ayuda: str
    seleccion: Literal["multiple"] = Field(default="multiple", description="Se puede marcar más de una alternativa.")
    alternativas: list[OpcionSalida]


class AlternativaSalida(OpcionSalida):
    complemento: ComplementoSalida | None = Field(
        default=None, description="Selección múltiple que se abre al elegir esta alternativa."
    )


class PreguntaSalida(BaseModel):
    id: str = Field(description="`duracion` o `p1` a `p5`.", examples=["p3"])
    etiqueta: str = Field(examples=["Pregunta 3 de 5"])
    titulo: str = Field(examples=["¿Qué les gustaría hacer?"])
    ayuda: str
    seleccion: Literal["unica"] = Field(default="unica", description="Siempre una sola alternativa (RN-5Q-01).")
    alternativas: list[AlternativaSalida]
    aviso: str | None = Field(default=None, description="Aviso que acompaña a la pregunta; solo en P4.")
    consentimiento: str | None = Field(default=None, description="Texto de la casilla de consentimiento; solo en P4.")


class CuestionarioSalida(BaseModel):
    preguntas: list[PreguntaSalida] = Field(
        description="La duración del viaje y P1 a P5, en el orden en que se preguntan."
    )


def _opcion(a: Alternativa) -> OpcionSalida:
    return OpcionSalida(id=a.id, texto=a.texto, detalle=a.detalle)


def _complemento(c: Complemento) -> ComplementoSalida:
    return ComplementoSalida(id=c.id, titulo=c.titulo, ayuda=c.ayuda, alternativas=[_opcion(a) for a in c.alternativas])


def _pregunta(p: Pregunta) -> PreguntaSalida:
    return PreguntaSalida(
        id=p.id,
        etiqueta=p.etiqueta,
        titulo=p.titulo,
        ayuda=p.ayuda,
        aviso=p.aviso,
        consentimiento=p.consentimiento,
        alternativas=[
            AlternativaSalida(
                id=a.id,
                texto=a.texto,
                detalle=a.detalle,
                complemento=_complemento(a.complemento) if a.complemento else None,
            )
            for a in p.alternativas
        ],
    )


@router.get(
    "/cuestionario",
    response_model=CuestionarioSalida,
    summary="Cuestionario: duración del viaje y preguntas P1 a P5",
    response_description="El cuestionario completo, en el orden en que se pregunta.",
    description="Textos e identificadores de las alternativas. Cada pregunta admite una sola alternativa.",
    operation_id="ver_cuestionario",
)
def cuestionario() -> CuestionarioSalida:
    return CuestionarioSalida(preguntas=[_pregunta(p) for p in obtener_cuestionario().preguntas])
