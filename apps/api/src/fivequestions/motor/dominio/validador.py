"""Etapa 5 del motor (#28): validador determinista, independiente del planificador.

Revisa un plan terminado contra las restricciones duras y el catálogo sin reutilizar el filtro, así detecta un error
del planificador o una propuesta inválida del LLM. Devuelve códigos de violación, sin datos del turista.
"""

from collections import Counter
from collections.abc import Mapping
from enum import StrEnum

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.plan import TIPOS, Franja, Plan
from fivequestions.motor.dominio.restricciones import Restricciones


class Violacion(StrEnum):
    PRESUPUESTO = "presupuesto"
    CAPACIDAD = "capacidad"
    EXCLUSION = "exclusion"
    COSTO = "costo"
    FRANJA = "franja"
    DIA = "dia"
    OPCION_SIN_INDICAR = "opcion-sin-indicar"
    REPETIDO = "repetido"
    DESCONOCIDO = "desconocido"


def validar(plan: Plan, r: Restricciones, catalogo: Mapping[str, Candidato]) -> list[Violacion]:
    violaciones: list[Violacion] = []
    if plan.dias != r.dias:
        violaciones.append(Violacion.DIA)
    total = 0
    for item in plan.items:
        c = catalogo.get(item.candidato.id)
        if c is None or c != item.candidato:
            violaciones.append(Violacion.DESCONOCIDO)
            continue
        total += item.costo
        ultimo_dia = r.noches if item.franja is Franja.ALOJAMIENTO else r.dias
        if not 1 <= item.dia <= ultimo_dia:
            violaciones.append(Violacion.DIA)
        if c.tipo not in TIPOS[item.franja]:
            violaciones.append(Violacion.FRANJA)
        if item.costo != c.precio_por_persona * r.personas:
            violaciones.append(Violacion.COSTO)
        if not c.capacidad_min <= r.personas <= c.capacidad_max:
            violaciones.append(Violacion.CAPACIDAD)
        sin_opcion = any(a in c.alergenos and a not in c.opciones_sin for a in r.alergenos_excluidos)
        if (r.solo_accesibles and not c.accesible) or c.intensidad.nivel > r.intensidad_maxima.nivel or sin_opcion:
            violaciones.append(Violacion.EXCLUSION)
        if item.pedir_sin != c.alergenos & r.alergenos_excluidos & c.opciones_sin:
            violaciones.append(Violacion.OPCION_SIN_INDICAR)
    franjas = Counter((i.dia, i.franja) for i in plan.items)
    actividades = Counter(i.candidato.id for i in plan.items if i.franja in (Franja.MANANA, Franja.TARDE))
    if any(n > 1 for n in franjas.values()) or any(n > 1 for n in actividades.values()):
        violaciones.append(Violacion.REPETIDO)
    if total > r.presupuesto_total:
        violaciones.append(Violacion.PRESUPUESTO)
    return violaciones
