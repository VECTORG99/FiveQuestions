"""Del perfil al motor (#24): la traducción de las respuestas a restricciones.

Se llama `traduccion` y no `perfil`, para que al leer el paquete del motor «perfil» no signifique dos cosas
distintas: el perfil de viaje vive en `fivequestions.perfil`, y acá solo se traduce a `Restricciones`.
"""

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
