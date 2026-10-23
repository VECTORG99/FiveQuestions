"""Orquesta las cinco etapas del motor (arc42 §8.3, ADR-02 y HD-FQ-MOTOR-001).

El orden es: restricciones, filtro duro, ranking, plan heurístico y validación. Si hay un proponente (el LLM de
`motor.aplicacion.llm`, #29), su propuesta se valida igual que el plan heurístico. Si no pasa, se entrega el
heurístico y el motivo queda en los logs, sin datos del turista.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from fivequestions.catalogo.aplicacion.consulta import ServicioDTO
from fivequestions.motor.aplicacion.catalogo import candidato_de
from fivequestions.motor.aplicacion.traduccion import restricciones_de
from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.filtro import filtrar
from fivequestions.motor.dominio.plan import Plan
from fivequestions.motor.dominio.planificador import anotar, planificar
from fivequestions.motor.dominio.ranking import PESOS, Pesos, ordenar
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.motor.dominio.validador import validar
from fivequestions.perfil.aplicacion.servicio import PerfilParaMotor
from fivequestions.vocabulario import Categoria, Motivo

VERSION_MOTOR = "motor-2026-10-v1"
_logger = logging.getLogger("fivequestions.motor")


class ErrorDelMotor(Exception):
    """El plan heurístico no pasó la validación: es un error del motor y no se entrega ningún plan."""


class Catalogo(Protocol):
    def servicios_de(self, destino: str) -> Sequence[ServicioDTO]: ...


@dataclass(frozen=True, slots=True)
class ContextoLLM:
    """Lo único que el LLM sabe del viaje. No lleva P4 ni nada derivado de P4 (HD-FQ-PRIV-001)."""

    dias: int
    personas: int
    presupuesto_total: int
    actividad: Categoria
    motivo: Motivo

    @property
    def noches(self) -> int:
        return self.dias - 1  # como Restricciones.noches


class Proponente(Protocol):
    """Propone un plan alternativo con los candidatos que ya pasaron el filtro (el LLM, #29)."""

    @property
    def version(self) -> str: ...

    def proponer(self, ordenados: Sequence[Candidato], contexto: ContextoLLM, heuristico: Plan) -> Plan | None: ...


@dataclass(frozen=True, slots=True)
class ResultadoMotor:
    """`version_prompt` queda aunque se entregue el heurístico: así se sabe que se intentó con el LLM (#29)."""

    plan: Plan
    origen: str
    version_motor: str
    version_pesos: str
    version_prompt: str | None = None


class GenerarPlan:
    def __init__(
        self,
        catalogo: Catalogo,
        *,
        destino: str = "valdivia",
        pesos: Pesos | None = None,
        proponente: Proponente | None = None,
    ) -> None:
        self._catalogo = catalogo
        self._destino = destino
        self._pesos = PESOS if pesos is None else pesos
        self._proponente = proponente

    def ejecutar(self, perfil: PerfilParaMotor) -> ResultadoMotor:
        r = restricciones_de(perfil)
        return self.con_restricciones(r)

    def con_restricciones(self, r: Restricciones) -> ResultadoMotor:
        candidatos = [candidato_de(s) for s in self._catalogo.servicios_de(self._destino)]
        por_id = {c.id: c for c in candidatos}
        ordenados = ordenar(filtrar(candidatos, r), r, self._pesos)
        heuristico = planificar(ordenados, r)
        if violaciones := validar(heuristico, r, por_id):
            _logger.error("el plan heurístico no pasó la validación", extra={"violaciones": sorted(set(violaciones))})
            raise ErrorDelMotor("el plan heurístico no pasó la validación")
        if self._proponente is None:
            return ResultadoMotor(heuristico, "heuristico", VERSION_MOTOR, self._pesos.version)
        version_prompt = self._proponente.version
        contexto = ContextoLLM(r.dias, r.personas, r.presupuesto_total, r.actividad, r.motivo)
        propuesta = self._proponente.proponer(ordenados, contexto, heuristico.sin_datos_de_salud())
        if propuesta is not None:
            propuesta = anotar(propuesta, r)  # las opciones a pedir las pone el motor, no el LLM
        if propuesta is not None and not (violaciones := validar(propuesta, r, por_id)):
            return ResultadoMotor(propuesta, "llm", VERSION_MOTOR, self._pesos.version, version_prompt)
        motivo = "sin propuesta" if propuesta is None else "propuesta inválida"
        _logger.warning(
            "se entrega el plan heurístico",
            extra={
                "motivo_caida": motivo,
                "violaciones": 0 if propuesta is None else sorted({v.value for v in violaciones}),
            },
        )
        return ResultadoMotor(heuristico, "heuristico", VERSION_MOTOR, self._pesos.version, version_prompt)
