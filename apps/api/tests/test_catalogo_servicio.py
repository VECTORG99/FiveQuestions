"""Reglas del servicio turístico que usan los filtros duros (RN-5Q-02, RN-5Q-03 y RN-5Q-05)."""

from dataclasses import replace

from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

BASE = ServicioTuristico(
    id="vdv-cabanas",
    destino="valdivia",
    tipo=TipoServicio.ALOJAMIENTO,
    nombre="Cabañas de ejemplo",
    descripcion="",
    zona="Niebla",
    latitud=-39.87,
    longitud=-73.40,
    precio_por_persona=20000,
    capacidad_min=2,
    capacidad_max=6,
    intensidad=Intensidad.BAJA,
    accesible=False,
    alergenos=frozenset(),
    opciones_sin=frozenset(),
    categorias=frozenset({Categoria.NATURALEZA}),
    motivos=frozenset({Motivo.FAMILIA_CON_NINOS}),
    es_ejemplo=True,
    fuente="Prueba",
)


def test_admite_grupo_dentro_de_la_capacidad() -> None:
    assert [BASE.admite_grupo(n) for n in (1, 2, 6, 7)] == [False, True, True, False]


def test_el_alojamiento_cobra_por_persona_y_noche() -> None:
    assert BASE.costo(personas=6, noches=4) == 20000 * 6 * 4


def test_lo_demas_cobra_por_persona_una_vez() -> None:
    almuerzo = replace(BASE, tipo=TipoServicio.GASTRONOMIA, precio_por_persona=15000)
    assert almuerzo.costo(personas=2, noches=4) == 30000


def test_apto_si_no_contiene_el_alergeno_o_tiene_opciones_sin_el() -> None:
    restaurante = replace(
        BASE,
        tipo=TipoServicio.GASTRONOMIA,
        alergenos=frozenset({Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS}),
        opciones_sin=frozenset({Alergeno.GLUTEN}),
    )
    assert restaurante.apto_para(Alergeno.GLUTEN)
    assert not restaurante.apto_para(Alergeno.CRUSTACEOS_Y_MARISCOS)
    assert restaurante.apto_para(Alergeno.LECHE)
