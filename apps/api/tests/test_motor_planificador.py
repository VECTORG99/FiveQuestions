"""Criterios de #27: el plan heurístico respeta presupuesto, capacidad y exclusiones por construcción, agrupa por
zona y cada ítem trae su justificación sin revelar P4."""

from hypothesis import given, settings

from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.filtro import filtrar
from fivequestions.motor.dominio.plan import ACTIVIDADES, TIPOS, Franja, Plan
from fivequestions.motor.dominio.planificador import planificar
from fivequestions.motor.dominio.ranking import ordenar
from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.vocabulario import (
    Alergeno,
    Categoria,
    Duracion,
    Intensidad,
    Motivo,
    Personas,
    Presupuesto,
    TipoServicio,
)
from motor_apoyo import candidatos_de_la_semilla, catalogos, restricciones, restricciones_libres

PALABRAS_DE_SALUD = ("salud", "alerg", "movilidad", "esfuerzo", "intensidad", "accesib", "gluten", "marisco")


def _plan(catalogo: list[Candidato], r: Restricciones) -> Plan:
    return planificar(ordenar(filtrar(catalogo, r), r), r)


def _revisar(plan: Plan, catalogo: list[Candidato], r: Restricciones) -> None:
    assert plan.total <= r.presupuesto_total
    ids = {c.id for c in catalogo}
    for item in plan.items:
        c = item.candidato
        assert c.id in ids
        assert c.tipo in TIPOS[item.franja]
        assert item.costo == c.precio_por_persona * r.personas
        assert c.capacidad_min <= r.personas <= c.capacidad_max
        assert c.accesible or not r.solo_accesibles
        assert c.intensidad.nivel <= r.intensidad_maxima.nivel
        assert not c.alergenos_sin_opcion(r.alergenos_excluidos)
        assert item.pedir_sin == c.alergenos & r.alergenos_excluidos
        assert item.porque
        assert not any(p in razon.lower() for razon in item.porque for p in PALABRAS_DE_SALUD)


@settings(max_examples=400, deadline=None)
@given(r=restricciones() | restricciones_libres(), catalogo=catalogos())
def test_el_plan_respeta_las_restricciones_con_catalogos_generados(r: Restricciones, catalogo: list[Candidato]) -> None:
    _revisar(_plan(catalogo, r), catalogo, r)


@settings(max_examples=400, deadline=None)
@given(r=restricciones() | restricciones_libres())
def test_el_plan_respeta_las_restricciones_con_la_semilla(r: Restricciones) -> None:
    semilla = candidatos_de_la_semilla()
    _revisar(_plan(semilla, r), semilla, r)


def test_cada_dia_se_agrupa_por_zona_y_hay_un_solo_alojamiento() -> None:
    r = traducir(
        Duracion.TRES_DIAS, Personas.DOS_PERSONAS, Presupuesto.MAS_DE_800000, Categoria.NATURALEZA, Motivo.DESCANSAR
    )

    plan = _plan(candidatos_de_la_semilla(), r)

    for dia in (1, 2, 3):
        del_dia = {i.franja: i.candidato for i in plan.del_dia(dia)}
        assert {Franja.MANANA, Franja.ALMUERZO, Franja.TARDE} <= set(del_dia)
        assert del_dia[Franja.ALMUERZO].zona == del_dia[Franja.MANANA].zona
    noches = [i for i in plan.items if i.franja is Franja.ALOJAMIENTO]
    assert [i.dia for i in noches] == [1, 2]
    assert len({i.candidato.id for i in noches}) == 1
    assert plan.avisos == ()


def test_un_dia_no_lleva_alojamiento() -> None:
    r = traducir(
        Duracion.UN_DIA, Personas.SOLO_YO, Presupuesto.HASTA_150000, Categoria.HISTORIA_Y_CULTURA, Motivo.AVENTURA
    )

    plan = _plan(candidatos_de_la_semilla(), r)

    assert plan.items
    assert all(i.franja is not Franja.ALOJAMIENTO for i in plan.items)


def test_con_poco_presupuesto_quedan_las_opciones_sin_costo_y_un_aviso() -> None:
    r = Restricciones(
        dias=3, personas=6, presupuesto_total=20_000, actividad=Categoria.NATURALEZA, motivo=Motivo.AVENTURA
    )

    plan = _plan(candidatos_de_la_semilla(), r)

    assert plan.total <= 20_000
    assert any(i.costo == 0 for i in plan.items)
    assert any("presupuesto mayor" in aviso for aviso in plan.avisos)


def test_movilidad_reducida_solo_recibe_lugares_accesibles_y_tranquilos() -> None:
    r = traducir(
        Duracion.DOS_DIAS,
        Personas.DOS_PERSONAS,
        Presupuesto.DE_400000_A_800000,
        Categoria.NATURALEZA,
        Motivo.DESCANSAR,
        solo_accesibles=True,
        intensidad_maxima=Intensidad.BAJA,
    )

    plan = _plan(candidatos_de_la_semilla(), r)

    assert plan.items
    assert all(i.candidato.accesible and i.candidato.intensidad is Intensidad.BAJA for i in plan.items)


def test_con_alergia_al_gluten_el_itinerario_indica_la_opcion_a_pedir() -> None:
    r = traducir(
        Duracion.TRES_DIAS,
        Personas.DOS_PERSONAS,
        Presupuesto.DE_400000_A_800000,
        Categoria.COMIDA_Y_CERVEZA,
        Motivo.ESCAPADA_EN_PAREJA,
        alergenos_excluidos=frozenset({Alergeno.GLUTEN}),
    )

    plan = _plan(candidatos_de_la_semilla(), r)

    almuerzos = [i for i in plan.items if i.franja is Franja.ALMUERZO]
    assert len(almuerzos) == 3
    assert all(i.pedir_sin == {Alergeno.GLUTEN} for i in almuerzos)  # en la semilla, todos los locales tienen gluten
    assert all(i.pedir_sin == frozenset() for i in plan.sin_datos_de_salud().items)


def test_sin_alojamiento_valido_el_aviso_no_culpa_al_presupuesto() -> None:
    r = traducir(
        Duracion.DOS_DIAS, Personas.DOS_PERSONAS, Presupuesto.MAS_DE_800000, Categoria.NATURALEZA, Motivo.AVENTURA
    )
    sin_alojamiento = [c for c in candidatos_de_la_semilla() if c.tipo is not TipoServicio.ALOJAMIENTO]

    plan = _plan(sin_alojamiento, r)

    assert "El plan no incluye alojamiento: no encontramos uno que cumpla todas tus respuestas." in plan.avisos
    assert not any("presupuesto" in aviso for aviso in plan.avisos)


def test_un_item_solo_en_su_dia_no_dice_que_esta_cerca_de_lo_demas() -> None:
    r = traducir(Duracion.UN_DIA, Personas.SOLO_YO, Presupuesto.HASTA_150000, Categoria.NATURALEZA, Motivo.AVENTURA)
    unica = next(
        c for c in candidatos_de_la_semilla() if c.tipo in ACTIVIDADES and c.capacidad_min == 1 and c.accesible
    )

    plan = _plan([unica], r)

    assert [i.candidato.id for i in plan.items] == [unica.id]
    assert f"Queda en {unica.zona}." in plan.items[0].porque
    assert not any("cerca de lo demás" in razon for razon in plan.items[0].porque)
