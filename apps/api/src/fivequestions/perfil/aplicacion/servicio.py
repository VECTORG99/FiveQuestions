"""Casos de uso del perfil: crear, editar (cada edición es una versión nueva) y consultar (RF-5Q-03 a RF-5Q-06)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fivequestions.cuestionario.aplicacion.validacion import ErrorDeRespuesta, validar_respuestas
from fivequestions.perfil.aplicacion.puertos import CifradorSalud, RepositorioPerfiles, VersionGuardada, VersionNueva
from fivequestions.perfil.dominio.perfil import DatosDeSalud, Respuestas, VersionDePerfil
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud


class RespuestasInvalidas(Exception):
    def __init__(self, errores: Sequence[ErrorDeRespuesta]) -> None:
        self.errores = list(errores)
        super().__init__(f"{len(self.errores)} respuesta(s) inválida(s)")  # sin valores: pueden ser de salud


class PerfilNoEncontrado(Exception):
    """No hay un perfil con ese id."""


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
        reloj: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repositorio = repositorio
        self._cifrador = cifrador
        self._reloj = reloj

    def crear(self, recibidas: RespuestasRecibidas) -> VersionDePerfil:
        respuestas = self._validar(recibidas)
        perfil_id = uuid4()
        nueva = self._version_nueva(perfil_id, respuestas)
        self._repositorio.crear(perfil_id, nueva)
        return self._version(perfil_id, 1, respuestas, nueva)

    def editar(self, perfil_id: UUID, recibidas: RespuestasRecibidas) -> VersionDePerfil:
        """Revalida todo y guarda una versión nueva; las anteriores se conservan (arc42 §6.1, ERR-04)."""
        respuestas = self._validar(recibidas)
        nueva = self._version_nueva(perfil_id, respuestas)
        numero = self._repositorio.agregar_version(perfil_id, nueva)
        if numero is None:
            raise PerfilNoEncontrado
        return self._version(perfil_id, numero, respuestas, nueva)

    def consultar(self, perfil_id: UUID) -> VersionDePerfil:
        guardada = self._repositorio.version_actual(perfil_id)
        if guardada is None:
            raise PerfilNoEncontrado
        return self._leer(guardada)

    def _leer(self, g: VersionGuardada) -> VersionDePerfil:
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
