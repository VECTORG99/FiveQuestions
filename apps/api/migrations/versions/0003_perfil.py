"""Perfil de viaje anónimo y versionado; P4 solo cifrada.

Revisión: 0003
Anterior: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "perfil",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version_actual", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version_actual >= 1", name=op.f("ck_perfil_version_actual_positiva")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_perfil")),
    )
    op.create_table(
        "perfil_version",
        sa.Column("perfil_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("duracion", sa.Text(), nullable=False),
        sa.Column("p1", sa.Text(), nullable=False),
        sa.Column("p2", sa.Text(), nullable=False),
        sa.Column("p3", sa.Text(), nullable=False),
        sa.Column("p5", sa.Text(), nullable=False),
        sa.Column("p4_cifrado", sa.LargeBinary(), nullable=False),
        sa.Column("consentimiento_salud_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["perfil_id"], ["perfil.id"], name=op.f("fk_perfil_version_perfil_id_perfil"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("perfil_id", "version", name=op.f("pk_perfil_version")),
    )


def downgrade() -> None:
    op.drop_table("perfil_version")
    op.drop_table("perfil")
