"""Criterios de #29 con clientes LLM falsos: lo inválido termina en el plan heurístico, el pedido no lleva P4, y el
tiempo máximo y el tope de gasto se respetan."""

import json
import logging
import time
from collections.abc import Callable

import pytest

from fivequestions.motor.aplicacion.generar import GenerarPlan, ResultadoMotor
from fivequestions.motor.aplicacion.llm import VERSION_PROMPT, LimiteDeGasto, PedidoLLM, ProponenteLLM
from fivequestions.motor.dominio.restricciones import Restricciones, traducir
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud
from llm_falso import (
    ClienteFalso,
    alojamiento_en_la_manana,
    cambiar_la_manana_y_la_tarde_del_dia_1,
    en_un_bloque_de_codigo,
    id_inventado,
    lo_mas_caro,
    repetir_la_referencia,
    sin_una_franja,
    texto_libre,
)
from motor_apoyo import CatalogoFijo, perfiles_enumerados, servicios_de_la_semilla

SEMILLA = servicios_de_la_semilla()
R = traducir(
    Duracion.DOS_DIAS,
    Personas.DOS_PERSONAS,
    Presupuesto.DE_400000_A_800000,
    Categoria.COMIDA_Y_CERVEZA,
    Motivo.ESCAPADA_EN_PAREJA,
    alergenos_excluidos=frozenset({Alergeno.GLUTEN}),
)
AJUSTADO = traducir(
    Duracion.DOS_DIAS, Personas.DOS_PERSONAS, Presupuesto.HASTA_150000, Categoria.NATURALEZA, Motivo.DESCANSAR
)
CAMPOS_DEL_VIAJE = {"dias", "noches", "personas", "presupuesto_total", "actividad", "motivo"}
CAMPOS_DEL_CANDIDATO = {"id", "tipo", "nombre", "zona", "precio_por_persona", "categorias", "motivos"}
TEXTOS_DE_P4 = {s.value.lower() for s in Salud} | {a.value.lower() for a in Alergeno}


def _motor(cliente: ClienteFalso, *, tiempo_maximo_s: float = 5.0, gasto: LimiteDeGasto | None = None) -> GenerarPlan:
    proponente = ProponenteLLM(cliente, tiempo_maximo_s=tiempo_maximo_s, gasto=gasto or LimiteDeGasto(1.0))
    return GenerarPlan(CatalogoFijo(SEMILLA), proponente=proponente)


def _heuristico(r: Restricciones) -> ResultadoMotor:
    return GenerarPlan(CatalogoFijo(SEMILLA)).con_restricciones(r)


@pytest.mark.parametrize(
    ("responder", "r", "motivo"),
    [
        (lo_mas_caro, AJUSTADO, "propuesta inválida"),  # el validador la rechaza por presupuesto
        (alojamiento_en_la_manana, R, "propuesta inválida"),  # y por franja
        (id_inventado, R, "sin propuesta"),
        (sin_una_franja, R, "sin propuesta"),
        (texto_libre, R, "sin propuesta"),
    ],
)
def test_un_llm_falso_que_propone_algo_invalido_termina_en_el_plan_heuristico(
    responder: Callable[[PedidoLLM], str], r: Restricciones, motivo: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    resultado = _motor(ClienteFalso(responder)).con_restricciones(r)

    assert (resultado.origen, resultado.version_prompt) == ("heuristico", VERSION_PROMPT)
    assert resultado.plan == _heuristico(r).plan
    (caida,) = [x for x in caplog.records if x.getMessage() == "se entrega el plan heurístico"]
    assert caida.__dict__["motivo_caida"] == motivo


def test_la_propuesta_mas_cara_rompe_el_presupuesto(caplog: pytest.LogCaptureFixture) -> None:
    _motor(ClienteFalso(lo_mas_caro)).con_restricciones(AJUSTADO)

    (caida,) = [x for x in caplog.records if x.getMessage() == "se entrega el plan heurístico"]
    assert "presupuesto" in caida.__dict__["violaciones"]


@pytest.mark.parametrize("responder", [repetir_la_referencia, en_un_bloque_de_codigo])
def test_una_propuesta_valida_se_entrega_con_la_version_del_prompt(responder: Callable[[PedidoLLM], str]) -> None:
    resultado = _motor(ClienteFalso(responder)).con_restricciones(R)

    assert (resultado.origen, resultado.version_prompt) == ("llm", VERSION_PROMPT)
    assert resultado.plan == _heuristico(R).plan  # mismas elecciones: mismos costos, «por qué» y opciones a pedir
    assert any(i.pedir_sin == {Alergeno.GLUTEN} for i in resultado.plan.items)  # el motor las anota de nuevo


def test_el_llm_reordena_y_el_motor_calcula_costos_y_razones() -> None:
    heuristico = _heuristico(R).plan

    resultado = _motor(ClienteFalso(cambiar_la_manana_y_la_tarde_del_dia_1)).con_restricciones(R)

    assert resultado.origen == "llm"
    por_franja = {(i.dia, i.franja.value): i for i in resultado.plan.items}
    antes = {(i.dia, i.franja.value): i for i in heuristico.items}
    assert por_franja[(1, "manana")].candidato == antes[(1, "tarde")].candidato
    assert por_franja[(1, "tarde")].candidato == antes[(1, "manana")].candidato
    assert all(i.costo == i.candidato.costo(R.personas) for i in resultado.plan.items)
    assert all(i.porque for i in resultado.plan.items)
    assert resultado.plan.total == heuristico.total


def test_el_pedido_al_llm_no_lleva_p4_en_1600_perfiles() -> None:
    cliente = ClienteFalso(repetir_la_referencia)
    motor = _motor(cliente)
    perfiles = perfiles_enumerados()

    for r in perfiles:
        motor.con_restricciones(r)

    assert len(cliente.pedidos) == len(perfiles) == 1600
    for pedido in cliente.pedidos:
        datos = json.loads(pedido.datos)
        assert set(datos) == {"viaje", "candidatos", "plan_de_referencia"}
        assert set(datos["viaje"]) == CAMPOS_DEL_VIAJE
        assert all(set(c) == CAMPOS_DEL_CANDIDATO for c in datos["candidatos"])  # ni alérgenos ni accesibilidad
        assert {x for c in datos["candidatos"] for x in c["categorias"]} <= {x.value for x in Categoria}
        assert {x for c in datos["candidatos"] for x in c["motivos"]} <= {x.value for x in Motivo}
        texto = (pedido.instrucciones + pedido.datos).lower()
        assert not any(p4 in texto for p4 in TEXTOS_DE_P4)


def test_un_llm_lento_se_corta_en_el_tiempo_maximo(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    lento = ClienteFalso(repetir_la_referencia, demora_s=2.0)

    inicio = time.monotonic()
    resultado = _motor(lento, tiempo_maximo_s=0.2).con_restricciones(R)

    assert time.monotonic() - inicio < 1.5
    assert resultado.origen == "heuristico"
    assert "el LLM no respondió a tiempo" in caplog.text


def test_un_llm_que_falla_termina_en_el_plan_heuristico_sin_el_detalle_del_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    falla = ClienteFalso(repetir_la_referencia, error=RuntimeError("detalle del proveedor"))

    resultado = _motor(falla).con_restricciones(R)

    assert resultado.origen == "heuristico"
    (registro,) = [x for x in caplog.records if x.getMessage() == "el LLM falló"]
    assert registro.__dict__["error"] == "RuntimeError"
    assert "detalle del proveedor" not in caplog.text


def test_con_el_tope_de_gasto_alcanzado_no_se_llama_al_llm() -> None:
    gasto = LimiteDeGasto(0.05)
    cliente = ClienteFalso(repetir_la_referencia, costo_usd=0.03)
    motor = _motor(cliente, gasto=gasto)

    origenes = [motor.con_restricciones(R).origen for _ in range(4)]

    assert origenes == ["llm", "llm", "heuristico", "heuristico"]  # la segunda cruza el tope y se cobra igual
    assert len(cliente.pedidos) == 2
    assert gasto.gastado == pytest.approx(0.06)


def test_el_tope_y_el_tiempo_no_pueden_ser_negativos() -> None:
    with pytest.raises(ValueError, match="tope"):
        LimiteDeGasto(-1)
    with pytest.raises(ValueError, match="tiempo"):
        ProponenteLLM(ClienteFalso(texto_libre), tiempo_maximo_s=0, gasto=LimiteDeGasto(1))
