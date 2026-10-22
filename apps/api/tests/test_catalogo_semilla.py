"""La semilla de ejemplo (#15) es válida, está marcada como ejemplo y da candidatos a cada alternativa
del cuestionario."""

from pathlib import Path

import pytest

from fivequestions.catalogo.adaptadores.archivos import ArchivoInvalido, leer_archivo
from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import validar_registro
from fivequestions.vocabulario import Alergeno, Categoria, Motivo, TipoServicio

SEMILLA = Path(__file__).resolve().parents[1] / "datos" / "catalogo_valdivia_ejemplo.json"


@pytest.fixture(scope="module")
def servicios() -> list[ServicioTuristico]:
    _, registros = leer_archivo(SEMILLA)
    validos = [validar_registro(r, fila) for fila, r in enumerate(registros, start=1)]
    assert all(isinstance(s, ServicioTuristico) for s in validos), [s for s in validos if isinstance(s, list)]
    return [s for s in validos if isinstance(s, ServicioTuristico)]


def test_todos_los_registros_estan_marcados_como_ejemplo(servicios: list[ServicioTuristico]) -> None:
    assert servicios and all(s.es_ejemplo for s in servicios)
    assert all("ejemplo" in s.fuente.lower() for s in servicios)


def test_incluye_los_lugares_del_prototipo(servicios: list[ServicioTuristico]) -> None:
    nombres = " | ".join(s.nombre for s in servicios)
    for lugar in ("Mercado Fluvial y costanera", "Jardín Botánico, Isla Teja", "Parque Oncol", "Fuerte de Niebla"):
        assert lugar in nombres


def test_cada_alternativa_de_p3_y_p5_tiene_actividades(servicios: list[ServicioTuristico]) -> None:
    salidas = [s for s in servicios if s.tipo in {TipoServicio.ACTIVIDAD, TipoServicio.ATRACTIVO}]
    assert {c for s in salidas for c in s.categorias} == set(Categoria)
    assert {m for s in salidas for m in s.motivos} == set(Motivo)


@pytest.mark.parametrize("personas", [1, 2, 3, 4, 5, 6, 8])
def test_hay_candidatos_de_cada_tipo_para_grupos_de_1_a_6_o_mas(
    servicios: list[ServicioTuristico], personas: int
) -> None:
    for tipo in TipoServicio:
        assert any(s.tipo is tipo and s.admite_grupo(personas) for s in servicios), (tipo, personas)


def test_hay_almuerzos_sin_gluten_y_sin_mariscos(servicios: list[ServicioTuristico]) -> None:
    comidas = [s for s in servicios if s.tipo is TipoServicio.GASTRONOMIA]
    for alergeno in (Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS):
        assert any(s.apto_para(alergeno) and alergeno in s.opciones_sin for s in comidas), alergeno
        assert any(not s.apto_para(alergeno) for s in comidas), f"ningún almuerzo excluido por {alergeno}"


def test_hay_opciones_sin_costo_y_accesibles(servicios: list[ServicioTuristico]) -> None:
    assert sum(1 for s in servicios if s.precio_por_persona == 0) >= 4
    assert any(s.accesible and s.tipo is TipoServicio.ALOJAMIENTO for s in servicios)
    assert sum(1 for s in servicios if s.accesible and s.tipo is not TipoServicio.ALOJAMIENTO) >= 4


def test_archivos_ilegibles_dan_un_mensaje_claro(tmp_path: Path) -> None:
    roto = tmp_path / "roto.json"
    roto.write_text("{", encoding="utf-8")
    otro_formato = tmp_path / "catalogo.xlsx"
    otro_formato.write_bytes(b"")

    with pytest.raises(ArchivoInvalido, match="JSON inválido en la línea 1"):
        leer_archivo(roto)
    with pytest.raises(ArchivoInvalido, match=r"usa \.json o \.csv"):
        leer_archivo(otro_formato)
    with pytest.raises(ArchivoInvalido, match="no existe"):
        leer_archivo(tmp_path / "no-esta.json")
