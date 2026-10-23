"""Tabla del itinerario. Solo la usa este módulo, y el contenido se guarda sin datos de salud (HD-FQ-PRIV-001)."""

from sqlalchemy import CheckConstraint, Column, DateTime, Integer, Table, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from fivequestions.shared.db import metadata

itinerario = Table(
    "itinerario",
    metadata,
    Column("id", Uuid, primary_key=True),
    # Sin llave foránea al perfil: cada módulo es dueño de sus tablas (ADR-01).
    Column("perfil_id", Uuid, nullable=False, index=True),
    Column("perfil_version", Integer, nullable=False),
    Column("estado", Text, nullable=False),
    Column("origen", Text, nullable=False),
    Column("dias", Integer, nullable=False),
    Column("contenido", JSONB, nullable=False),  # ítems por día y avisos
    Column("costo_total", Integer, nullable=False),
    Column("presupuesto", Integer, nullable=False),
    Column("version_motor", Text, nullable=False),
    Column("version_pesos", Text, nullable=False),
    Column("version_prompt", Text, nullable=True),
    Column("creado_en", DateTime(timezone=True), nullable=False),
    CheckConstraint("estado IN ('vigente', 'desactualizado')", name="estado"),
    CheckConstraint("origen IN ('heuristico', 'llm')", name="origen"),
    CheckConstraint("dias >= 1 AND perfil_version >= 1", name="dias_y_version"),
    # Q1 también en la base: ningún itinerario guardado supera su presupuesto.
    CheckConstraint("costo_total >= 0 AND costo_total <= presupuesto", name="dentro_del_presupuesto"),
)
