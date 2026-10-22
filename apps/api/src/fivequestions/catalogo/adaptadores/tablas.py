"""Tablas del catálogo. Solo las usa este módulo: los demás leen el catálogo por `catalogo.aplicacion`."""

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Table,
    Text,
    func,
)

from fivequestions.shared.db import metadata

destino = Table(
    "catalogo_destino",
    metadata,
    Column("id", Text, primary_key=True),
    Column("nombre", Text, nullable=False),
)

servicio = Table(
    "catalogo_servicio",
    metadata,
    Column("id", Text, primary_key=True),
    Column("destino_id", Text, ForeignKey("catalogo_destino.id"), nullable=False, index=True),
    Column("tipo", Text, nullable=False),
    Column("nombre", Text, nullable=False),
    Column("descripcion", Text, nullable=False, server_default=""),
    Column("zona", Text, nullable=False),
    Column("latitud", Float, nullable=False),
    Column("longitud", Float, nullable=False),
    Column("precio_por_persona", Integer, nullable=False),
    Column("capacidad_min", Integer, nullable=False),
    Column("capacidad_max", Integer, nullable=False),
    Column("intensidad", Text, nullable=False),
    Column("accesible", Boolean, nullable=False),
    Column("alergenos", ARRAY(Text), nullable=False),
    Column("opciones_sin", ARRAY(Text), nullable=False),
    Column("categorias", ARRAY(Text), nullable=False),
    Column("motivos", ARRAY(Text), nullable=False),
    Column("es_ejemplo", Boolean, nullable=False),
    Column("fuente", Text, nullable=False),
    Column("actualizado_en", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("tipo IN ('actividad', 'alojamiento', 'gastronomia', 'atractivo')", name="tipo"),
    CheckConstraint("intensidad IN ('baja', 'media', 'alta')", name="intensidad"),
    CheckConstraint("precio_por_persona >= 0", name="precio_no_negativo"),
    CheckConstraint("capacidad_min >= 1 AND capacidad_max >= capacidad_min", name="capacidad"),
    CheckConstraint("latitud BETWEEN -90 AND 90 AND longitud BETWEEN -180 AND 180", name="coordenadas"),
)
