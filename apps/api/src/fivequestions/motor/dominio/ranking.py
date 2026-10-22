"""Etapa 3 del motor (#26): ordena los candidatos válidos por afinidad con P3 y P5, sin agregar ni quitar ninguno.

El puntaje suma el peso de la actividad si el servicio es de la categoría elegida en P3 y el del motivo si sirve
al motivo de P5. A igual puntaje gana el más barato, y después el id, para que el orden sea reproducible. Los
pesos llevan versión y esa versión se guarda con el itinerario.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.restricciones import Restricciones


@dataclass(frozen=True, slots=True)
class Pesos:
    version: str = "pesos-2026-10-v1"
    actividad: int = 3
    motivo: int = 2


PESOS = Pesos()


def puntaje(c: Candidato, r: Restricciones, pesos: Pesos | None = None) -> int:
    pesos = PESOS if pesos is None else pesos  # resuelto en la llamada: si PESOS se reconfigura, se usa el nuevo
    return pesos.actividad * (r.actividad in c.categorias) + pesos.motivo * (r.motivo in c.motivos)


def ordenar(candidatos: Iterable[Candidato], r: Restricciones, pesos: Pesos | None = None) -> list[Candidato]:
    """Orden reproducible: a igual puntaje y costo decide `Candidato.id`, que es único por catálogo."""
    return sorted(candidatos, key=lambda c: (-puntaje(c, r, pesos), c.costo(r.personas, r.noches), c.id))
