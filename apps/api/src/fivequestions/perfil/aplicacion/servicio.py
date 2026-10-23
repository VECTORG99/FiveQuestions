"""Casos de uso del perfil: crear, editar (cada edición es una versión nueva) y consultar (RF-5Q-03 a RF-5Q-06).

El perfil es anónimo (ADR-08): al crearlo se entrega un token una sola vez, y leerlo o editarlo lo exige.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fivequestions.cuestionario.aplicacion.validacion import ErrorDeRespuesta, validar_respuestas
from fivequestions.perfil.aplicacion.puertos import (
    CifradorSalud,
    MotivoDeLectura,
    ObservadorDeEdicion,
    RegistroDeLecturas,
    RepositorioPerfiles,
    VersionGuardada,
    VersionNueva,
)
from fivequestions.perfil.dominio.exclusiones import derivar_exclusiones
from fivequestions.perfil.dominio.perfil import (
    DatosDeSalud,
    Pregunta,
    Respuestas,
    VersionDePerfil,
    respuestas_que_cambiaron,
)
from fivequestions.perfil.dominio.token import hash_del_token, nuevo_token, token_valido
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Intensidad, Motivo, Personas, Presupuesto, Salud

_logger = logging.getLogger("fivequestions.perfil")


class RespuestasInvalidas(Exception):
    def __init__(self, errores: Sequence[ErrorDeRespuesta]) -> None:
        self.errores = list(errores)
        super().__init__(f"{len(self.errores)} respuesta(s) inválida(s)")  # sin valores: pueden ser de salud


class PerfilNoEncontrado(Exception):
    """No hay un perfil con ese id."""


class AccesoDenegado(Exception):
    """El token no corresponde a este perfil."""


@dataclass(frozen=True, slots=True)
class RespuestasRecibidas:
    """Lo que envía el turista, todavía sin validar."""

    duracion: str | None = None
    p1: str | None = None
    p2: str | None = None
    p3: str | None = None
    p4: str | None = None
    p5: str | None = None
    alergenos: tuple[str, ...] = ()
    consentimiento_salud: bool = False

    def __repr__(self) -> str:
        return "RespuestasRecibidas(<reservado>)"


@dataclass(frozen=True, slots=True)
class PerfilCreado:
    version: VersionDePerfil
    token: str

    def __repr__(self) -> str:
        return f"PerfilCreado(perfil_id={self.version.perfil_id}, token=<reservado>)"


@dataclass(frozen=True, slots=True)
class PerfilEditado:
    """La versión nueva y qué preguntas cambiaron respecto de la anterior (#31)."""

    version: VersionDePerfil
    cambios: tuple[Pregunta, ...]


@dataclass(frozen=True, slots=True)
class PerfilParaMotor:
    """Lo que el motor ve del perfil: las respuestas sin P4 y las etiquetas de exclusión derivadas de P4."""

    perfil_id: UUID
    version: int
    duracion: Duracion
    personas: Personas
    presupuesto: Presupuesto
    actividad: Categoria
    motivo: Motivo
    solo_accesibles: bool
    intensidad_maxima: Intensidad
    alergenos_excluidos: frozenset[Alergeno]

    def __repr__(self) -> str:
        # Los alérgenos son parte de P4: nunca se muestran en un log ni en una traza (HD-FQ-PRIV-001).
        return (
            f"PerfilParaMotor(perfil_id={self.perfil_id}, version={self.version}, duracion={self.duracion!r}, "
            f"personas={self.personas!r}, presupuesto={self.presupuesto!r}, actividad={self.actividad!r}, "
            f"motivo={self.motivo!r}, solo_accesibles={self.solo_accesibles}, "
            f"intensidad_maxima={self.intensidad_maxima!r}, alergenos_excluidos=<reservado>)"
        )


CONSENTIMIENTO = ErrorDeRespuesta(
    "consentimiento_salud", "Para guardar la respuesta de salud necesitamos que marques la casilla de consentimiento."
)


def _valor(valor: str | None) -> str:
    if valor is None:  # no ocurre: la validación ya exigió todas las respuestas
        raise RespuestasInvalidas([])
    return valor


def _contexto(perfil_id: UUID) -> bytes:
    """Datos asociados del cifrado: un P4 cifrado no se puede mover a otro perfil."""
    return f"perfil:{perfil_id}".encode()


class ServicioPerfiles:
    def __init__(
        self,
        repositorio: RepositorioPerfiles,
        cifrador: CifradorSalud,
        lecturas: RegistroDeLecturas,
        reloj: Callable[[], datetime] = lambda: datetime.now(UTC),
        *,
        al_editar: Sequence[ObservadorDeEdicion] = (),
    ) -> None:
        self._repositorio = repositorio
        self._cifrador = cifrador
        self._lecturas = lecturas
        self._reloj = reloj
        self._al_editar = tuple(al_editar)

    def crear(self, recibidas: RespuestasRecibidas) -> PerfilCreado:
        """Crea el perfil y entrega su token; es la única vez que el token sale de la API."""
        respuestas = self._validar(recibidas)
        perfil_id = uuid4()
        token = nuevo_token()
        nueva = self._version_nueva(perfil_id, respuestas)
        self._repositorio.crear(perfil_id, hash_del_token(token), nueva)
        return PerfilCreado(self._version(perfil_id, 1, respuestas, nueva), token)

    def verificar_acceso(self, perfil_id: UUID, token: str) -> None:
        """Exige el token del perfil: PerfilNoEncontrado si no existe y AccesoDenegado si el token es de otro."""
        guardado = self._repositorio.hash_del_token(perfil_id)
        if guardado is None:
            raise PerfilNoEncontrado
        if not token_valido(token, guardado):
            raise AccesoDenegado

    def editar(self, perfil_id: UUID, token: str, recibidas: RespuestasRecibidas) -> PerfilEditado:
        """Revalida todo y, si algo cambió, guarda una versión nueva; las anteriores se conservan (arc42 §6.1, ERR-04).

        Para decir qué cambió hay que leer P4 de la versión anterior, y esa lectura queda auditada. Después avisa a
        los observadores, que dejan desactualizados los itinerarios anteriores (#31). Sin cambios no hay versión
        nueva ni aviso: los itinerarios siguen vigentes.
        """
        self.verificar_acceso(perfil_id, token)
        respuestas = self._validar(recibidas)
        anterior = self._repositorio.version_actual(perfil_id)
        if anterior is None:
            raise PerfilNoEncontrado
        vigente = self._leer(anterior, MotivoDeLectura.COMPARAR_VERSIONES)
        cambios = respuestas_que_cambiaron(vigente.respuestas, respuestas)
        if not cambios:
            return PerfilEditado(vigente, ())
        nueva = self._version_nueva(perfil_id, respuestas)
        numero = self._repositorio.agregar_version(perfil_id, nueva)
        if numero is None:
            raise PerfilNoEncontrado
        for observador in self._al_editar:
            try:
                observador(perfil_id, numero)
            except Exception:  # la versión ya está guardada, y al leer el itinerario igual se comparan versiones
                _logger.exception("un observador de la edición del perfil falló")
        return PerfilEditado(self._version(perfil_id, numero, respuestas, nueva), cambios)

    def version_vigente(self, perfil_id: UUID, token: str) -> int:
        """El número de la versión vigente, sin leer P4. Exige el token del perfil."""
        self.verificar_acceso(perfil_id, token)
        guardada = self._repositorio.version_actual(perfil_id)
        if guardada is None:
            raise PerfilNoEncontrado
        return guardada.version

    def consultar(self, perfil_id: UUID, token: str) -> VersionDePerfil:
        """La versión vigente, con P4, solo para quien tiene el token del perfil."""
        return self._leer(self._vigente(perfil_id, token), MotivoDeLectura.CONSULTA_DEL_DUENO)

    def para_motor(self, perfil_id: UUID, token: str) -> PerfilParaMotor:
        """El perfil vigente, sin la respuesta de salud: solo las etiquetas que se derivaron de ella."""
        version = self._leer(self._vigente(perfil_id, token), MotivoDeLectura.GENERAR_ITINERARIO)
        r = version.respuestas
        exclusiones = derivar_exclusiones(r.salud)
        return PerfilParaMotor(
            perfil_id=perfil_id,
            version=version.version,
            duracion=r.duracion,
            personas=r.personas,
            presupuesto=r.presupuesto,
            actividad=r.actividad,
            motivo=r.motivo,
            solo_accesibles=exclusiones.solo_accesibles,
            intensidad_maxima=exclusiones.intensidad_maxima,
            alergenos_excluidos=exclusiones.alergenos,
        )

    def alergenos_de_version(self, perfil_id: UUID, token: str, version: int) -> frozenset[Alergeno]:
        """Los alérgenos excluidos de una versión del perfil, para indicar en su itinerario qué pedir sin ellos."""
        self.verificar_acceso(perfil_id, token)
        guardada = next((v for v in self._repositorio.versiones(perfil_id) if v.version == version), None)
        if guardada is None:
            raise PerfilNoEncontrado
        salud = self._leer(guardada, MotivoDeLectura.CONSULTAR_ITINERARIO).respuestas.salud
        return derivar_exclusiones(salud).alergenos

    def _vigente(self, perfil_id: UUID, token: str) -> VersionGuardada:
        self.verificar_acceso(perfil_id, token)
        guardada = self._repositorio.version_actual(perfil_id)
        if guardada is None:
            raise PerfilNoEncontrado
        return guardada

    def _leer(self, g: VersionGuardada, motivo: MotivoDeLectura) -> VersionDePerfil:
        self._lecturas.registrar(g.perfil_id, g.version, motivo)  # antes de descifrar: toda lectura queda registrada
        salud = DatosDeSalud.desde_bytes(self._cifrador.descifrar(g.p4_cifrado, _contexto(g.perfil_id)))
        respuestas = Respuestas(
            duracion=Duracion(g.duracion),
            personas=Personas(g.p1),
            presupuesto=Presupuesto(g.p2),
            actividad=Categoria(g.p3),
            salud=salud,
            motivo=Motivo(g.p5),
        )
        return VersionDePerfil(g.perfil_id, g.version, respuestas, g.consentimiento_salud_en, g.creada_en)

    def _validar(self, r: RespuestasRecibidas) -> Respuestas:
        valores = {"duracion": r.duracion, "p1": r.p1, "p2": r.p2, "p3": r.p3, "p4": r.p4, "p5": r.p5}
        errores = validar_respuestas(valores, {"alergenos": r.alergenos})
        if not errores and r.p4 != Salud.PREFIERO_NO_DECIRLO and not r.consentimiento_salud:
            errores.append(CONSENTIMIENTO)
        if errores:
            raise RespuestasInvalidas(errores)
        return Respuestas(
            duracion=Duracion(_valor(r.duracion)),
            personas=Personas(_valor(r.p1)),
            presupuesto=Presupuesto(_valor(r.p2)),
            actividad=Categoria(_valor(r.p3)),
            salud=DatosDeSalud(Salud(_valor(r.p4)), frozenset(Alergeno(a) for a in r.alergenos)),
            motivo=Motivo(_valor(r.p5)),
        )

    def _version_nueva(self, perfil_id: UUID, respuestas: Respuestas) -> VersionNueva:
        ahora = self._reloj()
        return VersionNueva(
            duracion=respuestas.duracion.value,
            p1=respuestas.personas.value,
            p2=respuestas.presupuesto.value,
            p3=respuestas.actividad.value,
            p5=respuestas.motivo.value,
            p4_cifrado=self._cifrador.cifrar(respuestas.salud.a_bytes(), _contexto(perfil_id)),
            consentimiento_salud_en=ahora if respuestas.salud.requiere_consentimiento else None,
            creada_en=ahora,
        )

    @staticmethod
    def _version(perfil_id: UUID, numero: int, respuestas: Respuestas, nueva: VersionNueva) -> VersionDePerfil:
        return VersionDePerfil(perfil_id, numero, respuestas, nueva.consentimiento_salud_en, nueva.creada_en)
