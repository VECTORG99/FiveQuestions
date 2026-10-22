"""Etapa 2 del motor (#25): filtrado duro determinista (RN-5Q-02 a RN-5Q-05).

Deja fuera todo candidato que no admite al grupo, que no cumple las exclusiones de salud o que, por sí solo, supera
el presupuesto. Las etapas siguientes, y el LLM, trabajan solo con lo que pasa este filtro (HD-FQ-MOTOR-001).
"""

from collections.abc import Iterable
from enum import StrEnum

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.vocabulario import TipoServicio


class Exclusion(StrEnum):
    CAPACIDAD = "capacidad"
    ACCESIBILIDAD = "accesibilidad"
    INTENSIDAD = "intensidad"
    ALERGENOS = "alergenos"
    SIN_NOCHES = "sin-noches"
    PRESUPUESTO = "presupuesto"


def exclusion(c: Candidato, r: Restricciones) -> Exclusion | None:
    """La primera restricción dura que el candidato no cumple, o None si las cumple todas."""
    if not c.capacidad_min <= r.personas <= c.capacidad_max:
        return Exclusion.CAPACIDAD
    if r.solo_accesibles and not c.accesible:
        return Exclusion.ACCESIBILIDAD
    if c.intensidad.nivel > r.intensidad_maxima.nivel:
        return Exclusion.INTENSIDAD
    if c.alergenos_sin_opcion(r.alergenos_excluidos):
        return Exclusion.ALERGENOS
    if c.tipo is TipoServicio.ALOJAMIENTO and r.noches == 0:
        return Exclusion.SIN_NOCHES
    if c.costo(r.personas, r.noches) > r.presupuesto_total:
        return Exclusion.PRESUPUESTO
    return None


def filtrar(candidatos: Iterable[Candidato], r: Restricciones) -> list[Candidato]:
    return [c for c in candidatos if exclusion(c, r) is None]
