"""Consulta del cuestionario: la usan el adaptador HTTP y, por esta capa, los demás módulos."""

from fivequestions.cuestionario.dominio.modelo import Cuestionario
from fivequestions.cuestionario.dominio.textos import CUESTIONARIO


def obtener_cuestionario() -> Cuestionario:
    """El cuestionario vigente: la duración del viaje y P1 a P5, con sus alternativas."""
    return CUESTIONARIO
