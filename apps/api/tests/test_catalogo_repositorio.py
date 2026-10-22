"""Criterios de #13: el catálogo etiquetado se guarda y se lee en PostgreSQL real, y un destino nuevo no pide código."""

import uuid
from collections.abc import Iterator
from dataclasses import replace

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect

import fivequestions.catalogo.adaptadores.tablas  # noqa: F401  registra las tablas en el metadata
from conftest import config_alembic
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.consulta import ConsultarCatalogo
from fivequestions.catalogo.dominio.servicio import Destino, ServicioTuristico
from fivequestions.shared.db import metadata
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

pytestmark = pytest.mark.integracion


def servicio(id_: str, destino: str, **cambios: object) -> ServicioTuristico:
    base = ServicioTuristico(
        id=id_,
        destino=destino,
        tipo=TipoServicio.GASTRONOMIA,
        nombre="Restaurante de prueba",
        descripcion="Cocina del sur",
        zona="Centro",
        latitud=-39.8142,
        longitud=-73.2459,
        precio_por_persona=15000,
        capacidad_min=1,
        capacidad_max=40,
        intensidad=Intensidad.BAJA,
        accesible=True,
        alergenos=frozenset({Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS}),
        opciones_sin=frozenset({Alergeno.GLUTEN}),
        categorias=frozenset({Categoria.COMIDA_Y_CERVEZA}),
        motivos=frozenset({Motivo.DESCANSAR, Motivo.ESCAPADA_EN_PAREJA}),
        es_ejemplo=True,
        fuente="Prueba",
    )
    return replace(base, **cambios)  # type: ignore[arg-type]


@pytest.fixture(scope="module")
def engine(url_base: str) -> Iterator[Engine]:
    e = create_engine(url_base)
    yield e
    e.dispose()


def test_guarda_y_lee_todas_las_etiquetas(engine: Engine) -> None:
    repo = RepositorioCatalogoSQL(engine)
    destino = f"valdivia-{uuid.uuid4().hex[:6]}"
    original = servicio(f"{destino}-restaurante", destino)

    repo.guardar([Destino(destino, "Valdivia")], [original])

    assert repo.servicios_de(destino) == [original]


def test_guardar_es_idempotente_y_actualiza(engine: Engine) -> None:
    repo = RepositorioCatalogoSQL(engine)
    destino = f"valdivia-{uuid.uuid4().hex[:6]}"
    original = servicio(f"{destino}-r1", destino)
    repo.guardar([Destino(destino, "Valdivia")], [original])

    actualizado = replace(original, precio_por_persona=18000, alergenos=frozenset())
    repo.guardar([Destino(destino, "Valdivia")], [actualizado])
    repo.guardar([Destino(destino, "Valdivia")], [actualizado])

    assert repo.servicios_de(destino) == [actualizado]


def test_un_destino_nuevo_es_solo_datos(engine: Engine) -> None:
    """Agregar un destino distinto de Valdivia no requiere cambiar código (RNF-05, arc42 §8.6)."""
    repo = RepositorioCatalogoSQL(engine)
    sufijo = uuid.uuid4().hex[:6]
    valdivia, frutillar = f"valdivia-{sufijo}", f"frutillar-{sufijo}"
    repo.guardar(
        [Destino(valdivia, "Valdivia"), Destino(frutillar, "Frutillar")],
        [servicio(f"{valdivia}-a", valdivia), servicio(f"{frutillar}-a", frutillar, zona="Costanera")],
    )

    consulta = ConsultarCatalogo(repo)

    assert [s.id for s in consulta.servicios_de(frutillar)] == [f"{frutillar}-a"]
    assert [s.id for s in consulta.servicios_de(valdivia)] == [f"{valdivia}-a"]
    assert {d.id for d in consulta.destinos()} >= {valdivia, frutillar}


def test_la_consulta_entrega_copias_con_las_etiquetas(engine: Engine) -> None:
    repo = RepositorioCatalogoSQL(engine)
    destino = f"valdivia-{uuid.uuid4().hex[:6]}"
    original = servicio(f"{destino}-r", destino)
    repo.guardar([Destino(destino, "Valdivia")], [original])

    (dto,) = ConsultarCatalogo(repo).servicios_de(destino)

    assert dto.precio_por_persona == 15000
    assert (dto.capacidad_min, dto.capacidad_max) == (1, 40)
    assert dto.intensidad is Intensidad.BAJA and dto.accesible
    assert dto.alergenos == {Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS}
    assert dto.opciones_sin == {Alergeno.GLUTEN}
    assert dto.categorias == {Categoria.COMIDA_Y_CERVEZA}
    assert dto.es_ejemplo


def test_la_migracion_del_catalogo_sube_y_baja(base_vacia: str) -> None:
    config = config_alembic(base_vacia)
    e = create_engine(base_vacia)
    try:
        command.upgrade(config, "0002")
        assert {"catalogo_destino", "catalogo_servicio"} <= set(inspect(e).get_table_names())
        command.downgrade(config, "0001")
        assert not {"catalogo_destino", "catalogo_servicio"} & set(inspect(e).get_table_names())
    finally:
        e.dispose()


def test_las_migraciones_coinciden_con_las_tablas_declaradas(engine: Engine) -> None:
    with engine.connect() as conexion:
        diferencias = compare_metadata(MigrationContext.configure(conexion), metadata)
    assert diferencias == []


@pytest.mark.parametrize("tipo", list(TipoServicio))
@pytest.mark.parametrize("intensidad", list(Intensidad))
def test_la_base_acepta_cada_valor_del_vocabulario(engine: Engine, tipo: TipoServicio, intensidad: Intensidad) -> None:
    """compare_metadata no compara los CHECK: esta prueba detecta un valor nuevo del vocabulario sin su migración."""
    destino = f"d-{uuid.uuid4().hex[:10]}"
    repositorio = RepositorioCatalogoSQL(engine)

    repositorio.guardar(
        [Destino(destino, "Destino de prueba")], [servicio(f"s-{destino}", destino, tipo=tipo, intensidad=intensidad)]
    )

    (guardado,) = repositorio.servicios_de(destino)
    assert (guardado.tipo, guardado.intensidad) == (tipo, intensidad)
