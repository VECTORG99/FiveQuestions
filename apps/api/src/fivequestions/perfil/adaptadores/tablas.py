"""Tablas del perfil. Solo las usa este módulo; P4 se guarda únicamente cifrada (`p4_cifrado`)."""

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    LargeBinary,
    Table,
    Text,
    Uuid,
)

from fivequestions.shared.db import metadata

perfil = Table(
    "perfil",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("version_actual", Integer, nullable=False),
    Column("token_hash", LargeBinary, nullable=False),  # SHA-256 del token; el token nunca se guarda
    Column("creado_en", DateTime(timezone=True), nullable=False),
    Column("actualizado_en", DateTime(timezone=True), nullable=False),
    CheckConstraint("version_actual >= 1", name="version_actual_positiva"),
)

perfil_version = Table(
    "perfil_version",
    metadata,
    Column("perfil_id", Uuid, ForeignKey("perfil.id", ondelete="CASCADE"), primary_key=True),
    Column("version", Integer, primary_key=True),
    Column("duracion", Text, nullable=False),
    Column("p1", Text, nullable=False),
    Column("p2", Text, nullable=False),
    Column("p3", Text, nullable=False),
    Column("p5", Text, nullable=False),
    Column("p4_cifrado", LargeBinary, nullable=False),
    Column("consentimiento_salud_en", DateTime(timezone=True), nullable=True),
    Column("creada_en", DateTime(timezone=True), nullable=False),
)

# Auditoría de lecturas de P4 (arc42 §8.2): cuándo, de qué versión y para qué; nunca su contenido.
# Sin llave foránea, para que el registro sobreviva al perfil.
perfil_lectura_p4 = Table(
    "perfil_lectura_p4",
    metadata,
    Column("id", BigInteger, Identity(), primary_key=True),
    Column("perfil_id", Uuid, nullable=False, index=True),
    Column("version", Integer, nullable=False),
    Column("motivo", Text, nullable=False),
    Column("request_id", Text, nullable=True),
    Column("ocurrido_en", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "motivo IN ('consulta-del-dueno', 'generar-itinerario', 'consultar-itinerario', 'comparar-versiones')",
        name="motivo",
    ),
)
