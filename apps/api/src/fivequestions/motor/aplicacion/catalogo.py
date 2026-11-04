"""Del catálogo al motor (#25): cada servicio del catálogo, leído por `catalogo.aplicacion`, se vuelve un candidato."""

from fivequestions.catalogo.aplicacion.consulta import ServicioDTO
from fivequestions.motor.dominio.candidato import Candidato


def candidato_de(s: ServicioDTO) -> Candidato:
    return Candidato(
        id=s.id,
        tipo=s.tipo,
        nombre=s.nombre,
        zona=s.zona,
        latitud=s.latitud,
        longitud=s.longitud,
        precio_por_persona=s.precio_por_persona,
        capacidad_min=s.capacidad_min,
        capacidad_max=s.capacidad_max,
        intensidad=s.intensidad,
        accesible=s.accesible,
        alergenos=s.alergenos,
        opciones_sin=s.opciones_sin,
        categorias=s.categorias,
        motivos=s.motivos,
        es_ejemplo=s.es_ejemplo,
        descripcion=s.descripcion,
        fuente=s.fuente,
    )
