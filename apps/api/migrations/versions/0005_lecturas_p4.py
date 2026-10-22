"""Auditoría de lecturas de P4: cuándo, de qué versión y para qué, sin su contenido (arc42 §8.2).

Revisión: 0005
Anterior: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "perfil_lectura_p4",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("perfil_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("request_id", sa.Text(), nullable=True),
        sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "motivo IN ('consulta-del-dueno', 'generar-itinerario')", name=op.f("ck_perfil_lectura_p4_motivo")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_perfil_lectura_p4")),
    )
    op.create_index(op.f("ix_perfil_lectura_p4_perfil_id"), "perfil_lectura_p4", ["perfil_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_perfil_lectura_p4_perfil_id"), table_name="perfil_lectura_p4")
    op.drop_table("perfil_lectura_p4")
