"""Conexión a PostgreSQL y metadatos compartidos para las tablas de cada módulo.

Cada módulo declara sus tablas en sus propios adaptadores sobre este `metadata`;
ningún módulo lee ni escribe las tablas de otro (ADR-01).
"""

from typing import Any

from sqlalchemy import Engine, MetaData, Pool, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

CONVENCION_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=CONVENCION_NOMBRES)

_PREFIJOS_SIN_DRIVER = ("postgresql://", "postgres://")


def normalizar_url(url: str) -> str:
    """Usa el driver psycopg 3 aunque la URL no lo indique."""
    for prefijo in _PREFIJOS_SIN_DRIVER:
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo) :]
    return url


def crear_engine(url: str, *, poolclass: type[Pool] | None = None) -> Engine:
    """Único lugar donde se arma el engine; `poolclass` permite NullPool para Alembic y comandos."""
    opciones: dict[str, Any] = {"pool_pre_ping": True, "connect_args": {"connect_timeout": 3}}
    if poolclass is not None:
        opciones["poolclass"] = poolclass
    return create_engine(normalizar_url(url), **opciones)


def base_responde(engine: Engine) -> bool:
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True
