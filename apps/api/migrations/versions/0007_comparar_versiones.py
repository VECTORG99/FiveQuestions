"""Motivo de lectura de P4 al editar: comparar con la versión anterior para decir qué cambió (#31).

Revisión: 0007
Anterior: 0006
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MOTIVOS_ANTES = "motivo IN ('consulta-del-dueno', 'generar-itinerario', 'consultar-itinerario')"
MOTIVOS = "motivo IN ('consulta-del-dueno', 'generar-itinerario', 'consultar-itinerario', 'comparar-versiones')"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", type_="check")
    op.create_check_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", MOTIVOS)


def downgrade() -> None:
    # Si ya hay lecturas «comparar-versiones», la restricción anterior no se puede crear y la bajada falla:
    # la auditoría no se borra para poder volver atrás.
    op.drop_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", type_="check")
    op.create_check_constraint(op.f("ck_perfil_lectura_p4_motivo"), "perfil_lectura_p4", MOTIVOS_ANTES)
