"""Del perfil al motor (#24): el perfil llega por `perfil.aplicacion`, ya sin P4, y aquí se traduce a restricciones."""

from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.perfil.aplicacion.servicio import PerfilParaMotor


def restricciones_de(perfil: PerfilParaMotor) -> Restricciones:
    return traducir(
        perfil.duracion,
        perfil.personas,
        perfil.presupuesto,
        perfil.actividad,
        perfil.motivo,
        solo_accesibles=perfil.solo_accesibles,
        intensidad_maxima=perfil.intensidad_maxima,
        alergenos_excluidos=perfil.alergenos_excluidos,
    )
