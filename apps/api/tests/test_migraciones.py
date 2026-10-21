"""Criterio de #7: `alembic upgrade head` corre sobre una base vacía (y vuelve atrás sin errores)."""

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text

from conftest import config_alembic

pytestmark = pytest.mark.integracion


def _revision_actual(url: str) -> str | None:
    engine = create_engine(url)
    with engine.connect() as conexion:
        fila = conexion.execute(text("SELECT version_num FROM alembic_version")).first()
    engine.dispose()
    return None if fila is None else str(fila[0])


def test_upgrade_head_sobre_base_vacia_y_downgrade_base(base_vacia: str) -> None:
    config = config_alembic(base_vacia)
    head = ScriptDirectory.from_config(config).get_current_head()

    command.upgrade(config, "head")
    assert _revision_actual(base_vacia) == head

    command.downgrade(config, "base")
    assert _revision_actual(base_vacia) is None

    command.upgrade(config, "head")
    assert _revision_actual(base_vacia) == head


def test_hay_una_sola_cabeza_de_migraciones() -> None:
    config = config_alembic("postgresql+psycopg://fq@localhost/fq")
    assert len(ScriptDirectory.from_config(config).get_heads()) == 1
