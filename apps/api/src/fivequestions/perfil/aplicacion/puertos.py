"""Puertos del perfil: dónde se guardan las versiones y quién cifra P4."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class VersionGuardada:
    """Una versión tal como se persiste: P4 llega ya cifrada y el repositorio nunca la ve en claro."""

    perfil_id: UUID
    version: int
    duracion: str
    p1: str
    p2: str
    p3: str
    p5: str
    p4_cifrado: bytes
    consentimiento_salud_en: datetime | None
    creada_en: datetime


@dataclass(frozen=True, slots=True)
class VersionNueva:
    """Una versión por guardar; el repositorio le asigna el número."""

    duracion: str
    p1: str
    p2: str
    p3: str
    p5: str
    p4_cifrado: bytes
    consentimiento_salud_en: datetime | None
    creada_en: datetime


class RepositorioPerfiles(Protocol):
    def crear(self, perfil_id: UUID, token_hash: bytes, version: VersionNueva) -> None:
        """Crea el perfil con su versión 1 y el hash de su token."""
        ...

    def hash_del_token(self, perfil_id: UUID) -> bytes | None:
        """El hash guardado del token, o None si el perfil no existe."""
        ...

    def agregar_version(self, perfil_id: UUID, version: VersionNueva) -> int | None:
        """Agrega la versión siguiente y la deja como actual; devuelve su número, o None si el perfil no existe."""
        ...

    def version_actual(self, perfil_id: UUID) -> VersionGuardada | None: ...

    def versiones(self, perfil_id: UUID) -> list[VersionGuardada]: ...


class CifradorSalud(Protocol):
    def cifrar(self, datos: bytes, contexto: bytes) -> bytes: ...

    def descifrar(self, cifrado: bytes, contexto: bytes) -> bytes: ...
