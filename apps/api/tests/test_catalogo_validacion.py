"""Criterios de #14: cada etiqueta obligatoria faltante produce un rechazo claro y un servicio completo pasa."""

import pytest

from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import ErrorDeRegistro, validar_registro
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

COMPLETO_JSON: dict[str, object] = {
    "id": "vdv-almuerzo-costanera",
    "destino": "valdivia",
    "tipo": "gastronomia",
    "nombre": "Restaurante de ejemplo en la costanera",
    "descripcion": "Cocina del sur frente al río.",
    "zona": "Centro",
    "latitud": -39.8136,
    "longitud": -73.2477,
    "precio_por_persona": 16000,
    "capacidad_min": 1,
    "capacidad_max": 40,
    "intensidad": "baja",
    "accesible": True,
    "alergenos": ["gluten", "crustaceos-y-mariscos"],
    "opciones_sin": ["gluten"],
    "categorias": ["comida-y-cerveza"],
    "motivos": ["descansar", "escapada-en-pareja"],
    "es_ejemplo": True,
    "fuente": "Datos de ejemplo del MVP",
}

COMPLETO_CSV: dict[str, object] = {
    **{k: str(v) for k, v in COMPLETO_JSON.items()},
    "precio_por_persona": "16.000",
    "accesible": "sí",
    "es_ejemplo": "si",
    "alergenos": "gluten|crustaceos-y-mariscos",
    "opciones_sin": "gluten",
    "categorias": "comida-y-cerveza",
    "motivos": "descansar|escapada-en-pareja",
}


def errores(registro: dict[str, object], fila: int = 3) -> list[ErrorDeRegistro]:
    resultado = validar_registro(registro, fila)
    assert isinstance(resultado, list), "se esperaba un rechazo"
    return resultado


@pytest.mark.parametrize("registro", [COMPLETO_JSON, COMPLETO_CSV], ids=["json", "csv"])
def test_un_servicio_completo_pasa_sin_advertencias(registro: dict[str, object]) -> None:
    servicio = validar_registro(registro, 1)

    assert isinstance(servicio, ServicioTuristico)
    assert servicio.tipo is TipoServicio.GASTRONOMIA
    assert servicio.precio_por_persona == 16000
    assert servicio.intensidad is Intensidad.BAJA
    assert servicio.alergenos == {Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS}
    assert servicio.opciones_sin == {Alergeno.GLUTEN}
    assert servicio.categorias == {Categoria.COMIDA_Y_CERVEZA}
    assert servicio.motivos == {Motivo.DESCANSAR, Motivo.ESCAPADA_EN_PAREJA}
    assert servicio.es_ejemplo and servicio.accesible


@pytest.mark.parametrize(
    ("campo", "texto_esperado"),
    [
        ("precio_por_persona", "falta el precio por persona"),
        ("capacidad_min", "falta la capacidad mínima"),
        ("capacidad_max", "falta la capacidad máxima"),
        ("intensidad", "falta la intensidad física"),
        ("alergenos", "falta la información de alérgenos"),
    ],
)
@pytest.mark.parametrize("vacio", [None, ""], ids=["ausente", "vacio"])
def test_cada_etiqueta_obligatoria_faltante_rechaza_con_mensaje_claro(
    campo: str, texto_esperado: str, vacio: object
) -> None:
    registro = dict(COMPLETO_JSON)
    if vacio is None:
        del registro[campo]
    else:
        registro[campo] = vacio

    (error,) = errores(registro, fila=7)

    assert (error.fila, error.campo) == (7, campo)
    assert texto_esperado in error.motivo
    assert str(error).startswith(f"servicios, fila 7, campo «{campo}»: ")


def test_ninguno_declara_explicitamente_que_no_hay_alergenos() -> None:
    sin_alergenos = validar_registro({**COMPLETO_CSV, "alergenos": "ninguno", "opciones_sin": ""}, 1)
    lista_vacia = validar_registro({**COMPLETO_JSON, "alergenos": [], "opciones_sin": []}, 1)

    assert isinstance(sin_alergenos, ServicioTuristico) and sin_alergenos.alergenos == frozenset()
    assert isinstance(lista_vacia, ServicioTuristico) and lista_vacia.alergenos == frozenset()


def test_precio_cero_es_sin_costo_y_negativo_se_rechaza() -> None:
    gratis = validar_registro({**COMPLETO_JSON, "precio_por_persona": 0}, 1)
    assert isinstance(gratis, ServicioTuristico) and gratis.precio_por_persona == 0

    (error,) = errores({**COMPLETO_JSON, "precio_por_persona": -5})
    assert error.campo == "precio_por_persona" and "0 o más" in error.motivo


def test_capacidad_maxima_menor_que_la_minima() -> None:
    (error,) = errores({**COMPLETO_JSON, "capacidad_min": 6, "capacidad_max": 4})
    assert error.campo == "capacidad_max" and "menor que la mínima" in error.motivo


@pytest.mark.parametrize(
    ("campo", "valor", "texto_esperado"),
    [
        ("tipo", "hotel", "usa: actividad, alojamiento, gastronomia, atractivo"),
        ("intensidad", "extrema", "usa: baja, media, alta"),
        ("alergenos", ["gluten", "polen"], "«polen» no es válido"),
        ("categorias", "playa", "«playa» no es válido"),
        ("latitud", -120, "entre -90 y 90"),
        ("longitud", "oeste", "no es un número"),
        ("accesible", "quizás", "no es sí ni no"),
        ("id", "Mercado Fluvial", "minúsculas, números y guiones"),
        ("capacidad_min", "dos", "no es un número entero"),
    ],
)
def test_valores_invalidos_se_rechazan_con_el_motivo(campo: str, valor: object, texto_esperado: str) -> None:
    (error,) = errores({**COMPLETO_JSON, campo: valor})
    assert error.campo == campo and texto_esperado in error.motivo


def test_acumula_todos_los_errores_de_la_fila() -> None:
    registro = dict(COMPLETO_JSON)
    for campo in ("precio_por_persona", "intensidad", "alergenos"):
        del registro[campo]

    assert {e.campo for e in errores(registro)} == {"precio_por_persona", "intensidad", "alergenos"}


@pytest.mark.parametrize(
    "campo", ["id", "destino", "tipo", "nombre", "zona", "latitud", "longitud", "accesible", "es_ejemplo", "fuente"]
)
def test_los_demas_campos_obligatorios_tambien_se_exigen(campo: str) -> None:
    registro = {k: v for k, v in COMPLETO_JSON.items() if k != campo}

    resultado = errores(registro, fila=3)

    assert {e.campo for e in resultado} == {campo}
    assert any(e.motivo.startswith("falta") for e in resultado), resultado


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("precio_por_persona", "16.5"),
        ("capacidad_max", "4.0"),
        ("precio_por_persona", "160.00"),
        ("precio_por_persona", 16000.5),
    ],
)
def test_un_numero_con_decimales_no_se_convierte_en_otro(campo: str, valor: object) -> None:
    (error,) = errores({**COMPLETO_JSON, campo: valor}, fila=2)

    assert error.campo == campo
    assert "número entero" in error.motivo


def test_acepta_miles_con_punto_y_enteros_escritos_como_decimales() -> None:
    con_miles = validar_registro({**COMPLETO_CSV, "precio_por_persona": "16.000"}, 1)
    desde_planilla = validar_registro({**COMPLETO_JSON, "precio_por_persona": 16000.0, "capacidad_max": 40.0}, 1)

    assert isinstance(con_miles, ServicioTuristico) and con_miles.precio_por_persona == 16000
    assert isinstance(desde_planilla, ServicioTuristico) and desde_planilla.capacidad_max == 40


@pytest.mark.parametrize("valor", ["|||", " | "])
def test_una_celda_de_alergenos_vacia_en_sustancia_se_rechaza(valor: str) -> None:
    (error,) = errores({**COMPLETO_CSV, "alergenos": valor}, fila=4)

    assert error.campo == "alergenos"
    assert "falta la información de alérgenos" in error.motivo
