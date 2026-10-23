"""Entorno de Alembic: toma la URL de DATABASE_URL (o de la configuración que pasen las pruebas)."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

import fivequestions.catalogo.adaptadores.tablas
import fivequestions.itinerario.adaptadores.tablas
import fivequestions.perfil.adaptadores.tablas  # noqa: F401
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import crear_engine, metadata, normalizar_url

config = context.config
if config.config_file_name is not None and config.attributes.get("configurar_logs", True):
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = metadata


def _url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return normalizar_url(url)
    return normalizar_url(Configuracion().database_url)


def correr_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def correr_online() -> None:
    engine = crear_engine(_url(), poolclass=pool.NullPool)  # sin conexiones abiertas al terminar
    with engine.connect() as conexion:
        context.configure(connection=conexion, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    correr_offline()
else:
    correr_online()
