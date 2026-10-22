"""El «por qué» de cada ítem, armado solo con P3, P5, la zona y el costo (RD-06).

Nunca menciona la respuesta de salud: el itinerario se guarda y P4 no puede quedar en su texto (HD-FQ-PRIV-001).
"""

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.vocabulario import Categoria, Motivo

NOMBRE_ACTIVIDAD: dict[Categoria, str] = {
    Categoria.NATURALEZA: "naturaleza",
    Categoria.RIO_Y_NAVEGACION: "río y navegación",
    Categoria.HISTORIA_Y_CULTURA: "historia y cultura",
    Categoria.COMIDA_Y_CERVEZA: "comida y cerveza",
}
NOMBRE_MOTIVO: dict[Motivo, str] = {
    Motivo.DESCANSAR: "descansar",
    Motivo.AVENTURA: "aventura",
    Motivo.FAMILIA_CON_NINOS: "en familia con niños",
    Motivo.ESCAPADA_EN_PAREJA: "escapada en pareja",
    Motivo.TRABAJO_Y_TIEMPO_LIBRE: "trabajo y tiempo libre",
}


def pesos_clp(valor: int) -> str:
    return "$" + f"{valor:,}".replace(",", ".")


def porque(c: Candidato, r: Restricciones, costo: int, *, zona_del_dia: str | None, noches: int = 0) -> tuple[str, ...]:
    razones: list[str] = []
    if r.actividad in c.categorias:
        razones.append(f"Elegiste {NOMBRE_ACTIVIDAD[r.actividad]}.")
    if r.motivo in c.motivos:
        razones.append(f"Va con tu motivo: {NOMBRE_MOTIVO[r.motivo]}.")
    if noches:
        plural = "noche" if noches == 1 else "noches"
        razones.append(f"Un solo alojamiento para las {noches} {plural}, en {c.zona}.")
    elif zona_del_dia and c.zona == zona_del_dia:
        razones.append(f"Queda en {c.zona}, cerca de lo demás del día.")
    else:
        razones.append(f"Queda en {c.zona}.")
    if costo == 0:
        razones.append("Sin costo.")
    else:
        unidad = " por noche" if noches else ""
        razones.append(f"Cuesta {pesos_clp(costo)}{unidad} para el grupo y cabe en tu presupuesto.")
    return tuple(razones)
