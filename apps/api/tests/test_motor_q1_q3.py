"""Criterios de #28 (Q1, Q2 y Q3 sobre 1.600 perfiles) y caída al plan heurístico sin P4 en los logs."""

import dataclasses
import logging
from collections.abc import Sequence
from dataclasses import replace

import pytest
from hypothesis import given, settings

from fivequestions.motor.aplicacion.catalogo import candidato_de
from fivequestions.motor.aplicacion.generar import ContextoLLM, GenerarPlan
from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.plan import Franja, Plan
from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.motor.dominio.validador import Violacion, validar
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, TipoServicio
from motor_apoyo import CatalogoFijo, perfiles_enumerados, restricciones, servicios_de_la_semilla

SEMILLA = servicios_de_la_semilla()
POR_ID = {s.id: candidato_de(s) for s in SEMILLA}
MOTOR = GenerarPlan(CatalogoFijo(SEMILLA))


def test_q1_q2_q3_sin_violaciones_en_1600_perfiles() -> None:
    perfiles = perfiles_enumerados()
    motor = GenerarPlan(CatalogoFijo(SEMILLA))
    violaciones = {"Q1": 0, "Q2": 0, "Q3": 0, "validador": 0}

    for r in perfiles:
        plan = motor.con_restricciones(r).plan
        violaciones["Q1"] += plan.total > r.presupuesto_total
        for item in plan.items:
            c = item.candidato
            no_apto = c.tipo is TipoServicio.GASTRONOMIA and bool(c.alergenos_sin_opcion(r.alergenos_excluidos))
            violaciones["Q2"] += no_apto or item.pedir_sin != c.alergenos & r.alergenos_excluidos
            violaciones["Q3"] += not c.capacidad_min <= r.personas <= c.capacidad_max
        violaciones["validador"] += bool(validar(plan, r, POR_ID))

    assert len(perfiles) == 1600
    assert sum(r.personas == 6 for r in perfiles) == 400  # Q3: grupos de 6 o más
    assert sum(bool(r.alergenos_excluidos) for r in perfiles) == 1140  # Q2: con alergia
    assert violaciones == {"Q1": 0, "Q2": 0, "Q3": 0, "validador": 0}


@settings(max_examples=1000, deadline=None)
@given(r=restricciones())
def test_q1_q2_q3_por_propiedades_en_1000_perfiles_generados(r: Restricciones) -> None:
    plan = MOTOR.con_restricciones(r).plan

    assert plan.total <= r.presupuesto_total  # Q1
    for item in plan.items:
        c = item.candidato
        assert not c.alergenos_sin_opcion(r.alergenos_excluidos)  # Q2
        assert item.pedir_sin == c.alergenos & r.alergenos_excluidos
        assert c.capacidad_min <= r.personas <= c.capacidad_max  # Q3


def test_con_el_llm_apagado_el_motor_entrega_un_itinerario_valido() -> None:
    r = traducir(
        Duracion.DOS_DIAS, Personas.DOS_PERSONAS, Presupuesto.DE_150000_A_400000, Categoria.NATURALEZA, Motivo.DESCANSAR
    )

    resultado = GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(r)

    assert resultado.origen == "heuristico"
    assert resultado.plan.items and validar(resultado.plan, r, POR_ID) == []
    assert resultado.version_motor and resultado.version_pesos


R_ALERGIA = traducir(
    Duracion.DOS_DIAS,
    Personas.DOS_PERSONAS,
    Presupuesto.DE_400000_A_800000,
    Categoria.COMIDA_Y_CERVEZA,
    Motivo.ESCAPADA_EN_PAREJA,
    alergenos_excluidos=frozenset({Alergeno.GLUTEN, Alergeno.CRUSTACEOS_Y_MARISCOS}),
)


class ProponenteFijo:
    version = "prompt-prueba"

    def __init__(self, cambio: str) -> None:
        self.cambio = cambio
        self.recibido: tuple[ContextoLLM, Plan] | None = None

    def proponer(self, ordenados: Sequence[Candidato], contexto: ContextoLLM, heuristico: Plan) -> Plan | None:
        self.recibido = (contexto, heuristico)
        r = R_ALERGIA  # el proponente no recibe las restricciones de salud; la prueba las conoce
        if self.cambio == "ninguno":
            return None
        if self.cambio == "valido":
            return heuristico
        indice, pagado = next((n, i) for n, i in enumerate(heuristico.items) if i.costo > 0)
        if self.cambio == "precio":  # el LLM inventa un precio menor para un ítem con costo
            alterado = replace(pagado, candidato=replace(pagado.candidato, precio_por_persona=0), costo=0)
        else:  # el LLM cuela un servicio excluido por los alérgenos
            excluido = next(c for c in POR_ID.values() if c.alergenos_sin_opcion(r.alergenos_excluidos))
            alterado = replace(pagado, candidato=excluido, costo=excluido.costo(r.personas))
        items = list(heuristico.items)
        items[indice] = alterado
        return replace(heuristico, items=tuple(items))


@pytest.mark.parametrize("cambio", ["precio", "alergeno"])
def test_una_propuesta_invalida_termina_en_el_plan_heuristico(cambio: str, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    sin_propuesta = GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(R_ALERGIA)

    resultado = GenerarPlan(CatalogoFijo(SEMILLA), proponente=ProponenteFijo(cambio)).con_restricciones(R_ALERGIA)

    assert (resultado.origen, resultado.version_prompt) == ("heuristico", "prompt-prueba")
    assert resultado.plan == sin_propuesta.plan
    (registro,) = [r for r in caplog.records if r.name == "fivequestions.motor"]
    assert registro.getMessage() == "se entrega el plan heurístico"
    assert registro.__dict__["motivo_caida"] == "propuesta inválida"
    texto = str(registro.__dict__)
    assert "gluten" not in texto and "crustaceos" not in texto


def test_una_propuesta_valida_se_entrega_y_sin_propuesta_queda_el_heuristico() -> None:
    heuristico = GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(R_ALERGIA).plan
    valida = GenerarPlan(CatalogoFijo(SEMILLA), proponente=ProponenteFijo("valido")).con_restricciones(R_ALERGIA)
    ninguna = GenerarPlan(CatalogoFijo(SEMILLA), proponente=ProponenteFijo("ninguno")).con_restricciones(R_ALERGIA)

    assert (valida.origen, valida.plan) == ("llm", heuristico)  # el motor vuelve a anotar las opciones a pedir
    assert any(i.pedir_sin for i in valida.plan.items)
    assert ninguna.origen == "heuristico"


def test_el_llm_no_recibe_p4_ni_datos_derivados_de_p4() -> None:
    proponente = ProponenteFijo("valido")

    GenerarPlan(CatalogoFijo(SEMILLA), proponente=proponente).con_restricciones(R_ALERGIA)

    assert proponente.recibido is not None
    contexto, plan = proponente.recibido
    assert {f.name for f in dataclasses.fields(contexto)} == {
        "dias",
        "personas",
        "presupuesto_total",
        "actividad",
        "motivo",
    }
    assert all(i.pedir_sin == frozenset() for i in plan.items)


def test_el_validador_es_independiente_y_detecta_cada_violacion() -> None:
    r = traducir(
        Duracion.DOS_DIAS, Personas.DOS_PERSONAS, Presupuesto.DE_150000_A_400000, Categoria.NATURALEZA, Motivo.DESCANSAR
    )
    plan = GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(r).plan
    primero = plan.items[0]
    caro = replace(primero, candidato=replace(primero.candidato, precio_por_persona=10**7), costo=2 * 10**7)

    assert Violacion.DESCONOCIDO in validar(replace(plan, items=(caro, *plan.items[1:])), r, POR_ID)
    assert Violacion.COSTO in validar(replace(plan, items=(replace(primero, costo=1), *plan.items[1:])), r, POR_ID)
    assert Violacion.REPETIDO in validar(replace(plan, items=(primero, *plan.items)), r, POR_ID)
    assert Violacion.DIA in validar(replace(plan, dias=3), r, POR_ID)
    con_alergia = GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(R_ALERGIA).plan
    assert Violacion.OPCION_SIN_INDICAR in validar(con_alergia.sin_datos_de_salud(), R_ALERGIA, POR_ID)
    assert Violacion.PRESUPUESTO in validar(plan, replace(r, presupuesto_total=0), POR_ID)
    assert Violacion.CAPACIDAD in validar(plan, replace(r, personas=20), POR_ID)  # nadie admite 20
    alojado = replace(primero, franja=Franja.ALOJAMIENTO)
    assert Violacion.FRANJA in validar(replace(plan, items=(alojado, *plan.items[1:])), r, POR_ID)
    accesible = replace(r, solo_accesibles=True)
    assert Violacion.EXCLUSION in validar(plan, accesible, POR_ID)
