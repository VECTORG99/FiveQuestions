"""Repositorio de perfiles sobre PostgreSQL. Recibe P4 ya cifrada y nunca la descifra."""

from typing import Any
from uuid import UUID

from sqlalchemy import Engine, insert, select, update

from fivequestions.perfil.adaptadores import tablas
from fivequestions.perfil.aplicacion.puertos import VersionGuardada, VersionNueva


def _fila(perfil_id: UUID, numero: int, v: VersionNueva) -> dict[str, Any]:
    return {
        "perfil_id": perfil_id,
        "version": numero,
        "duracion": v.duracion,
        "p1": v.p1,
        "p2": v.p2,
        "p3": v.p3,
        "p5": v.p5,
        "p4_cifrado": v.p4_cifrado,
        "consentimiento_salud_en": v.consentimiento_salud_en,
        "creada_en": v.creada_en,
    }


def _guardada(f: Any) -> VersionGuardada:
    return VersionGuardada(
        perfil_id=f.perfil_id,
        version=f.version,
        duracion=f.duracion,
        p1=f.p1,
        p2=f.p2,
        p3=f.p3,
        p5=f.p5,
        p4_cifrado=bytes(f.p4_cifrado),
        consentimiento_salud_en=f.consentimiento_salud_en,
        creada_en=f.creada_en,
    )


class RepositorioPerfilesSQL:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def crear(self, perfil_id: UUID, token_hash: bytes, version: VersionNueva) -> None:
        with self._engine.begin() as conexion:
            conexion.execute(
                insert(tablas.perfil).values(
                    id=perfil_id,
                    version_actual=1,
                    token_hash=token_hash,
                    creado_en=version.creada_en,
                    actualizado_en=version.creada_en,
                )
            )
            conexion.execute(insert(tablas.perfil_version).values(_fila(perfil_id, 1, version)))

    def agregar_version(self, perfil_id: UUID, version: VersionNueva) -> int | None:
        with self._engine.begin() as conexion:
            # El UPDATE bloquea la fila del perfil: dos ediciones simultáneas obtienen números distintos.
            numero = conexion.execute(
                update(tablas.perfil)
                .where(tablas.perfil.c.id == perfil_id)
                .values(version_actual=tablas.perfil.c.version_actual + 1, actualizado_en=version.creada_en)
                .returning(tablas.perfil.c.version_actual)
            ).scalar_one_or_none()
            if numero is None:
                return None
            conexion.execute(insert(tablas.perfil_version).values(_fila(perfil_id, numero, version)))
            return int(numero)

    def hash_del_token(self, perfil_id: UUID) -> bytes | None:
        with self._engine.connect() as conexion:
            valor = conexion.execute(
                select(tablas.perfil.c.token_hash).where(tablas.perfil.c.id == perfil_id)
            ).scalar_one_or_none()
        return None if valor is None else bytes(valor)

    def version_actual(self, perfil_id: UUID) -> VersionGuardada | None:
        p, v = tablas.perfil, tablas.perfil_version
        consulta = select(v).join(p, (p.c.id == v.c.perfil_id) & (p.c.version_actual == v.c.version))
        with self._engine.connect() as conexion:
            fila = conexion.execute(consulta.where(p.c.id == perfil_id)).first()
        return None if fila is None else _guardada(fila)

    def versiones(self, perfil_id: UUID) -> list[VersionGuardada]:
        v = tablas.perfil_version
        with self._engine.connect() as conexion:
            filas = conexion.execute(select(v).where(v.c.perfil_id == perfil_id).order_by(v.c.version)).all()
        return [_guardada(f) for f in filas]
