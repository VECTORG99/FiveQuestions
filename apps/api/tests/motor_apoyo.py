"""Apoyo para las pruebas del motor: la semilla como candidatos y generadores de Hypothesis."""

from dataclasses import fields
from functools import cache
from itertools import cycle, product
from pathlib import Path

from hypothesis import strategies as st

from fivequestions.catalogo.adaptadores.archivos import leer_archivo
from fivequestions.catalogo.aplicacion.consulta import ServicioDTO
from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import validar_registro
from fivequestions.motor.aplicacion.catalogo import candidato_de
from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.perfil.dominio.exclusiones import derivar_exclusiones
from fivequestions.perfil.dominio.perfil import DatosDeSalud
from fivequestions.vocabulario import (
    Alergeno,
    Categoria,
    Duracion,
    Intensidad,
    Motivo,
    Personas,
    Presupuesto,
    Salud,
    TipoServicio,
)

SEMILLA = Path(__file__).resolve().parents[1] / "datos" / "catalogo_valdivia_ejemplo.json"
ZONAS = ["Centro", "Isla Teja", "Niebla y la costa", "Oncol y Curiñanco"]


@cache
def _servicios() -> tuple[ServicioDTO, ...]:
    _, registros = leer_archivo(SEMILLA)
    servicios = [validar_registro(r, fila) for fila, r in enumerate(registros, start=1)]
    if len(servicios) != len(registros):
        raise ValueError(f"la semilla tiene {len(registros) - len(servicios)} registros inválidos")
    nombres = {f.name for f in fields(ServicioDTO)}
    return tuple(
        ServicioDTO(**{n: getattr(s, n) for n in nombres}) for s in servicios if isinstance(s, ServicioTuristico)
    )


def servicios_de_la_semilla() -> list[ServicioDTO]:
    return list(_servicios())


def candidatos_de_la_semilla() -> list[Candidato]:
    return [candidato_de(s) for s in servicios_de_la_semilla()]


# CatalogoFijo y perfiles_enumerados los usa test_motor_q1_q3.py, que llega con #28 en esta misma pila.
class CatalogoFijo:
    def __init__(self, servicios: list[ServicioDTO]) -> None:
        self._servicios = servicios

    def servicios_de(self, destino: str) -> list[ServicioDTO]:
        return [s for s in self._servicios if s.destino == destino]


def _exclusiones(salud: Salud, alergenos: frozenset[Alergeno]) -> dict[str, object]:
    e = derivar_exclusiones(DatosDeSalud(salud, alergenos if salud is Salud.ALERGIA_ALIMENTARIA else frozenset()))
    return {
        "solo_accesibles": e.solo_accesibles,
        "intensidad_maxima": e.intensidad_maxima,
        "alergenos_excluidos": e.alergenos,
    }


def perfiles_enumerados() -> list[Restricciones]:
    """Cada combinación de duración, P1, P2, P3 y P5 una vez (1.600), con P4 y alérgenos rotando.

    Es distinto de `restricciones`, que genera al azar: este enumera todo el espacio para poder afirmar que se
    cubrió entero.
    """
    variantes_p4 = cycle(
        [(s, frozenset[Alergeno]()) for s in Salud if s is not Salud.ALERGIA_ALIMENTARIA]
        + [(Salud.ALERGIA_ALIMENTARIA, frozenset({a})) for a in Alergeno]
        + [(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS, Alergeno.LECHE}))]
    )
    perfiles = []
    for (d, p1, p2, p3, p5), (salud, alergenos) in zip(
        product(Duracion, Personas, Presupuesto, Categoria, Motivo), variantes_p4, strict=False
    ):
        perfiles.append(traducir(d, p1, p2, p3, p5, **_exclusiones(salud, alergenos)))  # type: ignore[arg-type]
    return perfiles


@st.composite
def restricciones(draw: st.DrawFn) -> Restricciones:
    """Perfiles como los del cuestionario: alternativas reales y exclusiones derivadas de P4."""
    salud = draw(st.sampled_from(Salud))
    alergenos = draw(st.frozensets(st.sampled_from(Alergeno), min_size=1, max_size=4))
    return traducir(
        draw(st.sampled_from(Duracion)),
        draw(st.sampled_from(Personas)),
        draw(st.sampled_from(Presupuesto)),
        draw(st.sampled_from(Categoria)),
        draw(st.sampled_from(Motivo)),
        **_exclusiones(salud, alergenos),  # type: ignore[arg-type]
    )


@st.composite
def restricciones_libres(draw: st.DrawFn) -> Restricciones:
    """Valores fuera del cuestionario, para estresar el ajuste al presupuesto."""
    return Restricciones(
        dias=draw(st.integers(1, 5)),
        personas=draw(st.integers(1, 8)),
        presupuesto_total=draw(st.integers(0, 1_500_000)),
        actividad=draw(st.sampled_from(Categoria)),
        motivo=draw(st.sampled_from(Motivo)),
        solo_accesibles=draw(st.booleans()),
        intensidad_maxima=draw(st.sampled_from(Intensidad)),
        alergenos_excluidos=draw(st.frozensets(st.sampled_from(Alergeno), max_size=3)),
    )


@st.composite
def candidato(draw: st.DrawFn) -> Candidato:
    minimo = draw(st.integers(1, 4))
    return Candidato(
        id=draw(st.uuids()).hex[:12],
        tipo=draw(st.sampled_from(TipoServicio)),
        nombre="Servicio generado",
        zona=draw(st.sampled_from(ZONAS)),
        latitud=draw(st.floats(-40.0, -39.6)),
        longitud=draw(st.floats(-73.5, -73.1)),
        precio_por_persona=draw(st.sampled_from([0, 0, 2_000, 8_000, 15_000, 25_000, 45_000, 90_000])),
        capacidad_min=minimo,
        capacidad_max=draw(st.integers(minimo, 40)),
        intensidad=draw(st.sampled_from(Intensidad)),
        accesible=draw(st.booleans()),
        alergenos=draw(st.frozensets(st.sampled_from(Alergeno), max_size=3)),
        opciones_sin=draw(st.frozensets(st.sampled_from(Alergeno), max_size=2)),
        categorias=draw(st.frozensets(st.sampled_from(Categoria), max_size=2)),
        motivos=draw(st.frozensets(st.sampled_from(Motivo), max_size=3)),
    )


def catalogos(max_size: int = 30) -> st.SearchStrategy[list[Candidato]]:
    return st.lists(candidato(), max_size=max_size, unique_by=lambda c: c.id)
