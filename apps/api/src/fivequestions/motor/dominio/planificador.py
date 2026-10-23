"""Etapa 4 del motor (#27): arma el plan por día agrupado por zona y lo ajusta al presupuesto.

1. Cada día, la mejor actividad todavía libre fija la zona. La tarde y el almuerzo se buscan en esa zona o, si no
   hay, en la más cercana. El alojamiento es uno solo para todas las noches.
2. Mientras el total supere el presupuesto, reemplaza el gasto más caro (un ítem o la estadía completa) por la
   mejor alternativa más barata de su franja; si no hay, deja la franja vacía. Lo gratuito nunca se quita, y el
   alojamiento puede quedar fuera (decisión provisional de #43).

Respeta el presupuesto, la capacidad y las exclusiones por construcción: solo usa candidatos que pasaron el filtro
duro, y termina con el total dentro del presupuesto porque cada ajuste baja el total.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Protocol

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.justificacion import Gustos, porque
from fivequestions.motor.dominio.plan import ACTIVIDADES, Franja, Item, Plan
from fivequestions.motor.dominio.restricciones import Restricciones
from fivequestions.vocabulario import Alergeno, TipoServicio

ESTADIA = (0, Franja.ALOJAMIENTO)
NOMBRE_FRANJA = {Franja.MANANA: "la mañana", Franja.ALMUERZO: "el almuerzo", Franja.TARDE: "la tarde"}
Clave = tuple[int, Franja]


class Viaje(Gustos, Protocol):
    """Lo que necesita `armar`, sin P4. Lo cumplen `Restricciones` y el contexto del LLM (#29)."""

    @property
    def dias(self) -> int: ...

    @property
    def noches(self) -> int: ...

    @property
    def personas(self) -> int: ...


def _cercana(opciones: Sequence[Candidato], ancla: Candidato | None) -> Candidato | None:
    """La mejor opción de la zona del ancla; si no hay, la más cercana. Las opciones ya vienen ordenadas."""
    if not opciones:
        return None
    if ancla is None:
        return opciones[0]
    misma_zona = [o for o in opciones if o.zona == ancla.zona]
    if misma_zona:
        return misma_zona[0]
    # A igual distancia gana la mejor del ranking: el índice es el desempate, sin depender de la igualdad de campos.
    return min(enumerate(opciones), key=lambda par: (round(par[1].distancia_km(ancla), 1), par[0]))[1]


def planificar(ordenados: Sequence[Candidato], r: Restricciones) -> Plan:
    """`ordenados` son los candidatos que pasaron el filtro duro, de mejor a peor."""
    actividades = [c for c in ordenados if c.tipo in ACTIVIDADES]
    comidas = [c for c in ordenados if c.tipo is TipoServicio.GASTRONOMIA]
    alojamientos = [c for c in ordenados if c.tipo is TipoServicio.ALOJAMIENTO]

    eleccion: dict[Clave, Candidato] = {}
    anclas: dict[int, Candidato] = {}
    for dia in range(1, r.dias + 1):
        en_uso = {c.id for c in eleccion.values()}
        manana = _cercana([c for c in actividades if c.id not in en_uso], None)
        if manana:
            eleccion[(dia, Franja.MANANA)] = anclas[dia] = manana
        en_uso = {c.id for c in eleccion.values()}
        tarde = _cercana([c for c in actividades if c.id not in en_uso], manana)
        if tarde:
            eleccion[(dia, Franja.TARDE)] = tarde
            anclas.setdefault(dia, tarde)
        comidas_libres = [c for c in comidas if c.id not in en_uso] or comidas
        almuerzo = _cercana(comidas_libres, anclas.get(dia))
        if almuerzo:
            eleccion[(dia, Franja.ALMUERZO)] = almuerzo
    estadia = alojamientos[0] if r.noches and alojamientos else None

    def total() -> int:
        # El alojamiento cobra por noche: costo(personas, noches) es noches × costo(personas). Por eso este total es
        # el mismo Plan.total que suma un ítem de alojamiento por noche, y cada ajuste del recorte lo baja.
        dias = sum(c.costo(r.personas) for c in eleccion.values())
        return dias + (estadia.costo(r.personas, r.noches) if estadia else 0)

    recortado = False
    while total() > r.presupuesto_total:
        recortado = True
        gastos: list[tuple[int, Clave]] = [
            (c.costo(r.personas), clave) for clave, c in eleccion.items() if c.precio_por_persona > 0
        ]
        if estadia and estadia.precio_por_persona > 0:
            gastos.append((estadia.costo(r.personas, r.noches), ESTADIA))
        gasto, clave = max(gastos)
        if clave == ESTADIA:
            mas_baratas = [a for a in alojamientos if a.costo(r.personas, r.noches) < gasto]
            estadia = mas_baratas[0] if mas_baratas else None
            continue
        dia, franja = clave
        actual = eleccion.pop(clave)
        en_uso = {c.id for c in eleccion.values()}
        grupo = comidas if franja is Franja.ALMUERZO else [c for c in actividades if c.id not in en_uso]
        mas_baratas = [c for c in grupo if c.costo(r.personas) < gasto]
        if franja is Franja.ALMUERZO:  # como en el primer pase: antes que repetir un local, uno libre
            mas_baratas = [c for c in mas_baratas if c.id not in en_uso] or mas_baratas
        reemplazo = _cercana(mas_baratas, actual)
        if reemplazo:
            eleccion[clave] = reemplazo

    return armar(
        eleccion,
        estadia,
        r,
        excluidos=r.alergenos_excluidos,
        recortado=recortado,
        habia_alojamiento=bool(alojamientos),
    )


def armar(
    eleccion: Mapping[Clave, Candidato],
    estadia: Candidato | None,
    v: Viaje,
    *,
    excluidos: frozenset[Alergeno] = frozenset(),
    recortado: bool = False,
    habia_alojamiento: bool = True,
) -> Plan:
    """El plan de una elección de candidatos por franja: costos, horas y «por qué» los calcula el motor.

    `excluidos` son los alérgenos que el perfil excluye, para indicar qué pedir sin ellos. La propuesta del LLM se
    arma sin ellos, y `anotar` los agrega después.
    """
    items: list[Item] = []
    huecos: list[str] = []
    for dia in range(1, v.dias + 1):
        del_dia = [eleccion[(dia, f)] for f in (Franja.MANANA, Franja.ALMUERZO, Franja.TARDE) if (dia, f) in eleccion]
        for franja in (Franja.MANANA, Franja.ALMUERZO, Franja.TARDE):
            c = eleccion.get((dia, franja))
            if c is None:
                huecos.append(f"{NOMBRE_FRANJA[franja]} del día {dia}")
                continue
            costo = c.costo(v.personas)
            # «Cerca de lo demás del día» solo si otro ítem del día queda en la misma zona, ya con los recortes.
            acompanado = sum(o.zona == c.zona for o in del_dia) >= 2
            items.append(
                Item(
                    dia,
                    franja,
                    c,
                    costo,
                    porque(c, v, costo, zona_del_dia=c.zona if acompanado else None),
                    c.opciones_a_pedir(excluidos),
                )
            )
        if estadia and dia <= v.noches:
            costo = estadia.costo(v.personas)
            items.append(
                Item(
                    dia,
                    Franja.ALOJAMIENTO,
                    estadia,
                    costo,
                    porque(estadia, v, costo, zona_del_dia=None, noches=v.noches),
                    estadia.opciones_a_pedir(excluidos),
                )
            )
    avisos: list[str] = []
    if huecos:
        avisos.append("No encontramos opciones que cumplan todas tus respuestas para " + ", ".join(huecos) + ".")
    if v.noches and estadia is None and habia_alojamiento:
        avisos.append("El plan no incluye alojamiento: ninguno cabe en el presupuesto junto con lo demás.")
    elif v.noches and estadia is None:
        avisos.append("El plan no incluye alojamiento: no encontramos uno que cumpla todas tus respuestas.")
    if avisos and recortado:
        avisos.append("Para ver más opciones, prueba con un presupuesto mayor o con menos días.")
    return Plan(v.dias, tuple(items), tuple(avisos))


def anotar(plan: Plan, r: Restricciones) -> Plan:
    """Vuelve a poner en cada ítem las opciones a pedir. Se usa con la propuesta del LLM, que las recibe vacías."""
    items = tuple(replace(i, pedir_sin=i.candidato.opciones_a_pedir(r.alergenos_excluidos)) for i in plan.items)
    return replace(plan, items=items)
