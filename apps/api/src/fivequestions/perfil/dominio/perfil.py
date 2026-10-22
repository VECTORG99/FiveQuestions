"""Perfil de viaje anónimo y versionado (RF-5Q-03 a RF-5Q-05, ADR-08).

Las respuestas de salud, P4 y sus alérgenos, forman `DatosDeSalud`. Es lo único que se cifra, y su
representación nunca muestra el contenido, así no llega a logs ni a trazas (HD-FQ-PRIV-001).
"""

import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud


@dataclass(frozen=True, slots=True)
class DatosDeSalud:
    salud: Salud
    alergenos: frozenset[Alergeno] = frozenset()

    def __post_init__(self) -> None:
        if (self.salud is Salud.ALERGIA_ALIMENTARIA) != bool(self.alergenos):
            raise ValueError("los alérgenos van solo, y siempre, con «Alergia alimentaria»")

    def __repr__(self) -> str:
        return "DatosDeSalud(<reservado>)"

    @property
    def requiere_consentimiento(self) -> bool:
        """Toda respuesta de P4 se guarda con consentimiento, salvo «Prefiero no decirlo», que no revela nada."""
        return self.salud is not Salud.PREFIERO_NO_DECIRLO

    def a_bytes(self) -> bytes:
        datos = {"p4": self.salud.value, "alergenos": sorted(a.value for a in self.alergenos)}
        return json.dumps(datos, separators=(",", ":")).encode("utf-8")

    @classmethod
    def desde_bytes(cls, datos: bytes) -> "DatosDeSalud":
        crudo = json.loads(datos)
        return cls(Salud(crudo["p4"]), frozenset(Alergeno(a) for a in crudo["alergenos"]))


@dataclass(frozen=True, slots=True)
class Respuestas:
    duracion: Duracion
    personas: Personas
    presupuesto: Presupuesto
    actividad: Categoria
    salud: DatosDeSalud
    motivo: Motivo


@dataclass(frozen=True, slots=True)
class VersionDePerfil:
    perfil_id: UUID
    version: int
    respuestas: Respuestas
    consentimiento_salud_en: datetime | None
    creada_en: datetime
