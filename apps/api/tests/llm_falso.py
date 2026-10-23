"""Clientes LLM falsos para las pruebas del puerto (#29). Solo existen en las pruebas y no hacen llamadas de red."""

import json
import time
from collections.abc import Callable
from typing import Any

from fivequestions.motor.aplicacion.llm import PedidoLLM, RespuestaLLM

ACTIVIDADES = {"actividad", "atractivo"}


class ClienteFalso:
    """Responde con `responder(pedido)` y guarda cada pedido. Puede demorarse, fallar o cobrar."""

    def __init__(
        self,
        responder: Callable[[PedidoLLM], str],
        *,
        costo_usd: float = 0.0,
        demora_s: float = 0.0,
        error: Exception | None = None,
    ) -> None:
        self.responder = responder
        self.costo_usd = costo_usd
        self.demora_s = demora_s
        self.error = error
        self.pedidos: list[PedidoLLM] = []

    def completar(self, pedido: PedidoLLM, *, tiempo_maximo_s: float) -> RespuestaLLM:
        self.pedidos.append(pedido)
        if self.demora_s:
            time.sleep(self.demora_s)
        if self.error is not None:
            raise self.error
        return RespuestaLLM(self.responder(pedido), self.costo_usd)


def _datos(pedido: PedidoLLM) -> dict[str, Any]:
    datos: dict[str, Any] = json.loads(pedido.datos)
    return datos


def repetir_la_referencia(pedido: PedidoLLM) -> str:
    return json.dumps(_datos(pedido)["plan_de_referencia"])


def en_un_bloque_de_codigo(pedido: PedidoLLM) -> str:
    return "Este es el plan:\n```json\n" + repetir_la_referencia(pedido) + "\n```"


def cambiar_la_manana_y_la_tarde_del_dia_1(pedido: PedidoLLM) -> str:
    referencia = _datos(pedido)["plan_de_referencia"]
    del_dia_1 = {i["franja"]: i for i in referencia["items"] if i["dia"] == 1}
    del_dia_1["manana"]["id"], del_dia_1["tarde"]["id"] = del_dia_1["tarde"]["id"], del_dia_1["manana"]["id"]
    return json.dumps(referencia)


def lo_mas_caro(pedido: PedidoLLM) -> str:
    """Las mismas franjas con el candidato más caro de cada tipo: no cabe en un presupuesto ajustado."""
    datos = _datos(pedido)
    referencia = datos["plan_de_referencia"]

    def mas_caro(tipos: set[str]) -> str:
        de_tipo = [c for c in datos["candidatos"] if c["tipo"] in tipos]
        return str(max(de_tipo, key=lambda c: c["precio_por_persona"])["id"])

    for item in referencia["items"]:
        item["id"] = mas_caro({"gastronomia"} if item["franja"] == "almuerzo" else ACTIVIDADES)
    if referencia["alojamiento"]:
        referencia["alojamiento"] = mas_caro({"alojamiento"})
    return json.dumps(referencia)


def alojamiento_en_la_manana(pedido: PedidoLLM) -> str:
    datos = _datos(pedido)
    referencia = datos["plan_de_referencia"]
    alojamiento = next(c["id"] for c in datos["candidatos"] if c["tipo"] == "alojamiento")
    next(i for i in referencia["items"] if i["franja"] == "manana")["id"] = alojamiento
    return json.dumps(referencia)


def id_inventado(pedido: PedidoLLM) -> str:
    referencia = _datos(pedido)["plan_de_referencia"]
    referencia["items"][0]["id"] = "servicio-que-no-existe"
    return json.dumps(referencia)


def sin_una_franja(pedido: PedidoLLM) -> str:
    referencia = _datos(pedido)["plan_de_referencia"]
    referencia["items"].pop()
    return json.dumps(referencia)


def texto_libre(pedido: PedidoLLM) -> str:
    return "Te recomiendo partir por el Jardín Botánico y almorzar en el mercado."
