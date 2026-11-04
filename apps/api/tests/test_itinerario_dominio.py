"""Unidades de #30: qué pedir sin alérgenos se calcula con datos del catálogo y las exclusiones de P4."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from fivequestions.itinerario.dominio.itinerario import Estado, ItemDeItinerario, Itinerario, Origen, ServicioDelItem
from fivequestions.vocabulario import Alergeno, TipoServicio

LOCAL = ServicioDelItem(
    id="local",
    tipo=TipoServicio.GASTRONOMIA,
    nombre="Almuerzo",
    zona="Centro",
    descripcion="Cocina del sur",
    es_ejemplo=True,
    alergenos=frozenset({Alergeno.GLUTEN, Alergeno.LECHE, Alergeno.PESCADO}),
    opciones_sin=frozenset({Alergeno.GLUTEN, Alergeno.LECHE}),
)
ITEM = ItemDeItinerario(
    dia=1, franja="almuerzo", hora="13:00", servicio=LOCAL, costo=20_000, porque=("Queda en Centro.",)
)


@pytest.mark.parametrize(
    ("excluidos", "pedir"),
    [
        (frozenset(), frozenset()),
        (frozenset({Alergeno.GLUTEN}), frozenset({Alergeno.GLUTEN})),
        (frozenset({Alergeno.GLUTEN, Alergeno.LECHE, Alergeno.MANI}), frozenset({Alergeno.GLUTEN, Alergeno.LECHE})),
    ],
)
def test_se_pide_sin_lo_que_el_local_ofrece_sin_y_el_turista_excluye(
    excluidos: frozenset[Alergeno], pedir: frozenset[Alergeno]
) -> None:
    assert ITEM.pedir_sin(excluidos) == pedir


def test_solo_puede_pedir_sin_si_el_local_ofrece_sin_alguno_de_sus_alergenos() -> None:
    sin_opciones = replace(ITEM, servicio=replace(LOCAL, opciones_sin=frozenset()))

    assert ITEM.puede_pedir_sin
    assert not sin_opciones.puede_pedir_sin


@pytest.mark.parametrize("cambio", [{"franja": "cena"}, {"dia": 0}, {"costo": -1}, {"porque": ()}])
def test_un_item_invalido_no_se_construye(cambio: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="franja"):
        replace(ITEM, **cambio)  # type: ignore[arg-type]


def test_un_itinerario_con_items_fuera_de_sus_dias_no_se_construye() -> None:
    with pytest.raises(ValueError, match="uno de sus días"):
        Itinerario(
            id=uuid4(),
            perfil_id=uuid4(),
            perfil_version=1,
            estado=Estado.VIGENTE,
            origen=Origen.HEURISTICO,
            dias=1,
            items=(replace(ITEM, dia=2),),
            avisos=(),
            presupuesto=100_000,
            version_motor="prueba",
            version_pesos="prueba",
            version_prompt=None,
            creado_en=datetime.now(UTC),
        )


def test_un_servicio_sin_coordenadas_no_las_inventa() -> None:
    servicio = ServicioDelItem("s", TipoServicio.ACTIVIDAD, "Paseo", "Centro", "", es_ejemplo=False)

    assert (servicio.latitud, servicio.longitud) == (None, None)


def test_un_servicio_del_item_conserva_su_fuente_oficial() -> None:
    servicio = ServicioDelItem(
        "s",
        TipoServicio.ACTIVIDAD,
        "Paseo fluvial",
        "Costanera",
        "Servicio oficial SERNATUR",
        es_ejemplo=False,
        fuente="SERNATUR - Registro Nacional de Prestadores de Servicios Turísticos (Valdivia)",
    )

    assert servicio.fuente == "SERNATUR - Registro Nacional de Prestadores de Servicios Turísticos (Valdivia)"
