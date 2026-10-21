"""Línea base: la base existe y Alembic la versiona; las tablas llegan con cada módulo.

Revisión: 0001
Anterior: ninguna
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
