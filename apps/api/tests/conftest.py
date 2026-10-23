"""Fixtures de prueba contra PostgreSQL real (HD-FQ-TEST-001).

Las pruebas de integración crean una base temporal vacía en el servidor indicado por
FQ_TEST_DATABASE_URL, le aplican las migraciones y la borran al terminar. No hay SQLite ni dobles.
"""

import base64
import os
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from fivequestions.catalogo.adaptadores.archivos import leer_archivo
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.carga import CargarCatalogo
from fivequestions.main import create_app
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import normalizar_url

RAIZ_API = Path(__file__).resolve().parents[1]
SEMILLA = RAIZ_API / "datos" / "catalogo_valdivia_ejemplo.json"

# Clave de P4 propia de cada sesión de pruebas: aleatoria y nunca la de un entorno real.
os.environ["P4_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(os.urandom(32)).decode()


def _url_servidor() -> str:
    url = os.environ.get("FQ_TEST_DATABASE_URL")
    if not url:
        pytest.fail(
            "Las pruebas de integración necesitan un PostgreSQL real: define FQ_TEST_DATABASE_URL "
            "(ver apps/api/README.md) o corre solo las unitarias con -m 'not integracion'.",
            pytrace=False,
        )
    return normalizar_url(url)


def config_alembic(url: str) -> Config:
    config = Config(str(RAIZ_API / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    config.attributes["configurar_logs"] = False
    return config


def _crear_base() -> tuple[str, str]:
    servidor = make_url(_url_servidor())
    nombre = f"fq_test_{uuid.uuid4().hex[:12]}"
    admin = create_engine(servidor, isolation_level="AUTOCOMMIT")
    with admin.connect() as conexion:
        conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
    admin.dispose()
    return nombre, servidor.set(database=nombre).render_as_string(hide_password=False)


def _borrar_base(nombre: str) -> None:
    admin = create_engine(make_url(_url_servidor()), isolation_level="AUTOCOMMIT")
    with admin.connect() as conexion:
        conexion.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture(name="config_alembic")
def _config_alembic() -> Callable[[str], Config]:
    """La configuración de Alembic para una URL, sin tocar los logs de pytest."""
    return config_alembic


@pytest.fixture
def base_vacia() -> Iterator[str]:
    """Una base recién creada, sin migraciones, solo para esta prueba."""
    nombre, url = _crear_base()
    try:
        yield url
    finally:
        _borrar_base(nombre)


@pytest.fixture
def base_migrada(base_vacia: str) -> str:
    """Una base recién creada y con todas las migraciones, solo para esta prueba."""
    command.upgrade(config_alembic(base_vacia), "head")
    return base_vacia


@pytest.fixture(scope="session")
def url_base() -> Iterator[str]:
    """Una base con todas las migraciones aplicadas, compartida por la sesión de pruebas."""
    nombre, url = _crear_base()
    try:
        command.upgrade(config_alembic(url), "head")
        yield url
    finally:
        _borrar_base(nombre)


@pytest.fixture
def cliente(url_base: str) -> Iterator[TestClient]:
    app = create_app(Configuracion(database_url=url_base, api_cors_origins="http://localhost:3000"))
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def url_con_semilla() -> Iterator[str]:
    """Una base migrada y con la semilla de Valdivia, compartida por las pruebas de punta a punta."""
    nombre, url = _crear_base()
    try:
        command.upgrade(config_alembic(url), "head")
        engine = create_engine(url)
        try:
            destinos, servicios = leer_archivo(SEMILLA)
            CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(destinos, servicios, permitir_ejemplo=True)
        finally:
            engine.dispose()
        yield url
    finally:
        _borrar_base(nombre)


@pytest.fixture
def cliente_con_semilla(url_con_semilla: str) -> Iterator[TestClient]:
    app = create_app(Configuracion(database_url=url_con_semilla, api_cors_origins="http://localhost:3000"))
    with TestClient(app) as c:
        yield c
