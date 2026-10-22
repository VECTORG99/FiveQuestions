"""Catálogo etiquetado: destinos y servicios turísticos con las etiquetas del arc42 §8.1.

Revisión: 0002
Anterior: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "catalogo_destino",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalogo_destino")),
    )
    op.create_table(
        "catalogo_servicio",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("destino_id", sa.Text(), nullable=False),
        sa.Column("tipo", sa.Text(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("descripcion", sa.Text(), server_default="", nullable=False),
        sa.Column("zona", sa.Text(), nullable=False),
        sa.Column("latitud", sa.Float(), nullable=False),
        sa.Column("longitud", sa.Float(), nullable=False),
        sa.Column("precio_por_persona", sa.Integer(), nullable=False),
        sa.Column("capacidad_min", sa.Integer(), nullable=False),
        sa.Column("capacidad_max", sa.Integer(), nullable=False),
        sa.Column("intensidad", sa.Text(), nullable=False),
        sa.Column("accesible", sa.Boolean(), nullable=False),
        sa.Column("alergenos", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("opciones_sin", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("categorias", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("motivos", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("es_ejemplo", sa.Boolean(), nullable=False),
        sa.Column("fuente", sa.Text(), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "tipo IN ('actividad', 'alojamiento', 'gastronomia', 'atractivo')", name=op.f("ck_catalogo_servicio_tipo")
        ),
        sa.CheckConstraint("intensidad IN ('baja', 'media', 'alta')", name=op.f("ck_catalogo_servicio_intensidad")),
        sa.CheckConstraint("precio_por_persona >= 0", name=op.f("ck_catalogo_servicio_precio_no_negativo")),
        sa.CheckConstraint(
            "capacidad_min >= 1 AND capacidad_max >= capacidad_min", name=op.f("ck_catalogo_servicio_capacidad")
        ),
        sa.CheckConstraint(
            "latitud BETWEEN -90 AND 90 AND longitud BETWEEN -180 AND 180",
            name=op.f("ck_catalogo_servicio_coordenadas"),
        ),
        sa.ForeignKeyConstraint(
            ["destino_id"],
            ["catalogo_destino.id"],
            name=op.f("fk_catalogo_servicio_destino_id_catalogo_destino"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalogo_servicio")),
    )
    op.create_index(op.f("ix_catalogo_servicio_destino_id"), "catalogo_servicio", ["destino_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_catalogo_servicio_destino_id"), table_name="catalogo_servicio")
    op.drop_table("catalogo_servicio")
    op.drop_table("catalogo_destino")
