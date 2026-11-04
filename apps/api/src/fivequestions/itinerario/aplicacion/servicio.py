"""Casos de uso del itinerario (#30): generarlo desde el perfil y consultarlo, siempre con el token del perfil.

Al editar el perfil, sus itinerarios anteriores quedan desactualizados y no se borran (#31, arc42 §6.1).

El motor recibe el perfil por `perfil.aplicacion`, ya sin P4. El itinerario se guarda sin datos de salud, y qué
opción sin alérgenos pedir se calcula al entregarlo con las exclusiones de su versión del perfil. Esa lectura de
P4 queda auditada, y solo ocurre si algún ítem ofrece una opción sin alérgenos.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from fivequestions.itinerario.dominio.itinerario import Estado, ItemDeItinerario, Itinerario, Origen, ServicioDelItem
from fivequestions.motor.aplicacion.generar import ResultadoMotor
from fivequestions.motor.aplicacion.traduccion import restricciones_de
from fivequestions.perfil.aplicacion.servicio import PerfilParaMotor
from fivequestions.vocabulario import Alergeno


class ItinerarioNoEncontrado(Exception):
    """No hay un itinerario con ese id."""


class RepositorioItinerarios(Protocol):
    def guardar(self, itinerario: Itinerario) -> None: ...

    def obtener(self, itinerario_id: UUID) -> Itinerario | None: ...

    def marcar_desactualizados(self, perfil_id: UUID, antes_de: int) -> int:
        """Deja desactualizados los itinerarios del perfil generados con una versión anterior; devuelve cuántos."""
        ...


class Perfiles(Protocol):
    """Lo que el itinerario usa del perfil. Lo implementa `perfil.aplicacion.servicio.ServicioPerfiles`."""

    def para_motor(self, perfil_id: UUID, token: str) -> PerfilParaMotor: ...

    def version_vigente(self, perfil_id: UUID, token: str) -> int: ...

    def alergenos_de_version(self, perfil_id: UUID, token: str, version: int) -> frozenset[Alergeno]: ...


class Motor(Protocol):
    """Lo que el itinerario usa del motor. Lo implementa `motor.aplicacion.generar.GenerarPlan`."""

    def ejecutar(self, perfil: PerfilParaMotor) -> ResultadoMotor: ...


@dataclass(frozen=True, slots=True)
class ItinerarioParaElDueno:
    """El itinerario y, por ítem y en el mismo orden, qué alérgenos pedir sin. Solo para quien tiene el token."""

    itinerario: Itinerario
    pedir_sin: tuple[frozenset[Alergeno], ...]

    def __repr__(self) -> str:
        return f"ItinerarioParaElDueno(id={self.itinerario.id}, pedir_sin=<reservado>)"


class DesactualizarItinerarios:
    """Observador de la edición del perfil (#31): sus itinerarios anteriores quedan desactualizados."""

    def __init__(self, repositorio: RepositorioItinerarios) -> None:
        self._repositorio = repositorio

    def __call__(self, perfil_id: UUID, version: int) -> None:
        self._repositorio.marcar_desactualizados(perfil_id, antes_de=version)


class ServicioItinerarios:
    def __init__(
        self,
        repositorio: RepositorioItinerarios,
        perfiles: Perfiles,
        motor: Motor,
        reloj: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repositorio = repositorio
        self._perfiles = perfiles
        self._motor = motor
        self._reloj = reloj

    def generar(self, perfil_id: UUID, token: str) -> ItinerarioParaElDueno:
        """Genera desde la versión vigente del perfil y guarda el resultado (ADR-05: en la misma solicitud)."""
        perfil = self._perfiles.para_motor(perfil_id, token)
        resultado = self._motor.ejecutar(perfil)
        items = tuple(
            ItemDeItinerario(
                dia=i.dia,
                franja=i.franja.value,
                hora=i.hora,
                servicio=ServicioDelItem(
                    id=i.candidato.id,
                    tipo=i.candidato.tipo,
                    nombre=i.candidato.nombre,
                    zona=i.candidato.zona,
                    descripcion=i.candidato.descripcion,
                    es_ejemplo=i.candidato.es_ejemplo,
                    alergenos=i.candidato.alergenos,
                    opciones_sin=i.candidato.opciones_sin,
                    latitud=i.candidato.latitud,
                    longitud=i.candidato.longitud,
                    fuente=i.candidato.fuente,
                ),
                costo=i.costo,
                porque=i.porque,
            )
            for i in resultado.plan.items
        )
        itinerario = Itinerario(
            id=uuid4(),
            perfil_id=perfil_id,
            perfil_version=perfil.version,
            estado=Estado.VIGENTE,
            origen=Origen(resultado.origen),
            dias=resultado.plan.dias,
            items=items,
            avisos=resultado.plan.avisos,
            presupuesto=restricciones_de(perfil).presupuesto_total,
            version_motor=resultado.version_motor,
            version_pesos=resultado.version_pesos,
            version_prompt=resultado.version_prompt,
            creado_en=self._reloj(),
        )
        self._repositorio.guardar(itinerario)
        return ItinerarioParaElDueno(itinerario, tuple(i.pedir_sin(perfil.alergenos_excluidos) for i in items))

    def consultar(self, itinerario_id: UUID, token: str) -> ItinerarioParaElDueno:
        """El itinerario guardado, solo con el token de su perfil."""
        itinerario = self._repositorio.obtener(itinerario_id)
        if itinerario is None:
            raise ItinerarioNoEncontrado
        vigente = self._perfiles.version_vigente(itinerario.perfil_id, token)  # exige el token
        if itinerario.perfil_version < vigente:  # aunque el aviso de la edición no haya quedado guardado
            itinerario = replace(itinerario, estado=Estado.DESACTUALIZADO)
        excluidos: frozenset[Alergeno] = frozenset()
        if any(i.puede_pedir_sin for i in itinerario.items):  # P4 se descifra solo si algún ítem lo necesita
            excluidos = self._perfiles.alergenos_de_version(itinerario.perfil_id, token, itinerario.perfil_version)
        return ItinerarioParaElDueno(itinerario, tuple(i.pedir_sin(excluidos) for i in itinerario.items))
