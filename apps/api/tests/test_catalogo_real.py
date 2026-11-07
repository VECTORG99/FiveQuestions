"""El catálogo real de Valdivia (#78), el que la guía del README manda a cargar (#41), es válido y no trae datos de
ejemplo: si alguien lo rompe al regenerarlo desde SERNATUR, falla la CI y no la carga en un servidor."""

from pathlib import Path

import pytest

from fivequestions.catalogo.adaptadores.archivos import leer_archivo
from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import validar_registro

CATALOGO = Path(__file__).resolve().parents[1] / "datos" / "catalogo_valdivia_sernatur.json"
# La comuna de Valdivia, con margen: de Punucapa y la costa (Curiñanco, Niebla) hasta el límite oriente.
LATITUD_VALDIVIA = (-40.2, -39.5)
LONGITUD_VALDIVIA = (-73.6, -72.8)


@pytest.fixture(scope="module")
def servicios() -> list[ServicioTuristico]:
    _, registros = leer_archivo(CATALOGO)
    validados = [validar_registro(r, fila) for fila, r in enumerate(registros, start=1)]
    errores = [v for v in validados if not isinstance(v, ServicioTuristico)]
    assert not errores, errores
    return [v for v in validados if isinstance(v, ServicioTuristico)]


def test_cada_servicio_es_valido_y_ninguno_es_de_ejemplo(servicios: list[ServicioTuristico]) -> None:
    assert servicios
    assert not any(s.es_ejemplo for s in servicios)  # entra sin --ejemplo, como en producción


def test_cada_servicio_cita_su_fuente(servicios: list[ServicioTuristico]) -> None:
    assert all("SERNATUR" in s.fuente for s in servicios)


def test_cada_servicio_queda_dentro_de_valdivia(servicios: list[ServicioTuristico]) -> None:
    fuera = [
        s.id
        for s in servicios
        if not (LATITUD_VALDIVIA[0] < s.latitud < LATITUD_VALDIVIA[1])
        or not (LONGITUD_VALDIVIA[0] < s.longitud < LONGITUD_VALDIVIA[1])
    ]
    assert not fuera, fuera  # #85: signos perdidos o latitud y longitud invertidas


def test_los_ids_no_se_repiten(servicios: list[ServicioTuristico]) -> None:
    ids = [s.id for s in servicios]
    assert len(ids) == len(set(ids))
