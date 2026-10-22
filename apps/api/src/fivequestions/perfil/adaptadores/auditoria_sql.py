"""Registro de lecturas de P4 sobre PostgreSQL, con el request_id de la solicitud que la pidió."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Engine, insert

from fivequestions.perfil.adaptadores import tablas
from fivequestions.perfil.aplicacion.puertos import MotivoDeLectura
from fivequestions.shared.logs import request_id_actual


class RegistroDeLecturasSQL:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def registrar(self, perfil_id: UUID, version: int, motivo: MotivoDeLectura) -> None:
        request_id = request_id_actual.get()
        with self._engine.begin() as conexion:
            conexion.execute(
                insert(tablas.perfil_lectura_p4).values(
                    perfil_id=perfil_id,
                    version=version,
                    motivo=motivo.value,
                    request_id=None if request_id == "-" else request_id,
                    ocurrido_en=datetime.now(UTC),
                )
            )
