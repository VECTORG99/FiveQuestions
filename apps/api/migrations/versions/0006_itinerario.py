"""Itinerarios guardados (#30) y el motivo de lectura de P4 al consultarlos.

Revisión: 0006
Anterior: 0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MOTIVOS_ANTES = "motivo IN ('consulta-del-dueno', 'generar-itinerario')"
MOTIVOS = "motivo IN ('consulta-del-dueno', 'generar-itinerario', 'consultar-itinerario')"


def upgrade() -> None:
    op.create_table(
        "itinerario",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("perfil_id", sa.Uuid(), nullable=False),
        sa.Column("perfil_version", sa.Integer(), nullable=False),
        sa.Column("estado", sa.Text(), nullable=False),
        sa.Column("origen", sa.Text(), nullable=False),
        sa.Column("dias", sa.Integer(), nullable=False),
        sa.Column("contenido", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("costo_total", sa.Integer(), nullable=False),
        sa.Column("presupuesto", sa.Integer(), nullable=False),
        sa.Column("version_motor", sa.Text(), nullable=False),
        sa.Column("version_pesos", sa.Text(), nullable=False),
        sa.Column("version_prompt", sa.Text(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("estado IN ('vigente', 'desactualizado')", name=op.f("ck_itinerario_estado")),
        sa.CheckConstraint("origen IN ('heuristico', 'llm')", name=op.f("ck_itinerario_origen")),
        sa.CheckConstraint("dias >= 1 AND perfil_version >= 1", name=op.f("ck_itinerario_dias_y_version")),
        sa.CheckConstraint(
            "costo_total >= 0 AND costo_total <= presupuesto", name=op.f("ck_itinerario_dentro_del_presupuesto")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_itinerario")),
    )
    op.create_index(op.f("ix_itinerario_perfil_id"), "itinerario", ["perfil_id"])
    op.drop_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", type_="check")
    op.create_check_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", MOTIVOS)


def downgrade() -> None:
    # Si ya hay lecturas «consultar-itinerario», la restricción anterior no se puede crear y la bajada falla:
    # la auditoría no se borra para poder volver atrás.
    op.drop_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", type_="check")
    op.create_check_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", MOTIVOS_ANTES)
    op.drop_index(op.f("ix_itinerario_perfil_id"), table_name="itinerario")
    op.drop_table("itinerario")
