"""Unidades de #30: qué pedir sin alérgenos se calcula con datos del catálogo y las exclusiones de P4."""

from dataclasses import replace

import pytest

from fivequestions.itinerario.dominio.itinerario import ItemDeItinerario, ServicioDelItem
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


def test_sin_opciones_sin_alergenos_no_hace_falta_leer_p4() -> None:
    sin_opciones = replace(ITEM, servicio=replace(LOCAL, opciones_sin=frozenset()))

    assert ITEM.puede_pedir_sin
    assert not sin_opciones.puede_pedir_sin


@pytest.mark.parametrize("cambio", [{"franja": "cena"}, {"dia": 0}, {"costo": -1}, {"porque": ()}])
def test_un_item_invalido_no_se_construye(cambio: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="franja"):
        replace(ITEM, **cambio)  # type: ignore[arg-type]
