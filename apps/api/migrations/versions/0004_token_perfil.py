"""Token anónimo del perfil: la base guarda solo su SHA-256 (ADR-08).

Revisión: 0004
Anterior: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("perfil", sa.Column("token_hash", sa.LargeBinary(), nullable=True))
    # Un perfil anterior al token recibe un hash al azar: nadie tiene su token, así que nadie puede leerlo.
    op.execute(
        "UPDATE perfil SET token_hash = sha256(convert_to(gen_random_uuid()::text, 'UTF8')) WHERE token_hash IS NULL"
    )
    op.alter_column("perfil", "token_hash", nullable=False)


def downgrade() -> None:
    op.drop_column("perfil", "token_hash")
