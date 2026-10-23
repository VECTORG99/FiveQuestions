"""El LLM como proponente del motor (ADR-02): reordena candidatos ya válidos, con tiempo máximo y tope de gasto.

- `ClienteLLM` es el puerto hacia el modelo. Recibe un `PedidoLLM` ya armado, sin P4 ni nada derivado de P4
  (ADR-03, HD-FQ-PRIV-001), y devuelve el texto de la respuesta y lo que costó.
- `ProponenteLLM` arma el pedido, aplica el tiempo máximo y el tope de gasto, e interpreta la respuesta como una
  elección de candidatos por franja. Los costos, las horas y el «por qué» los calcula el motor: el LLM no escribe
  texto para el turista.
- Si el LLM no responde a tiempo, falla, se alcanzó el tope de gasto o la respuesta no se puede interpretar, no hay
  propuesta y el motor entrega el plan heurístico. Si la propuesta se interpreta pero rompe una restricción, la
  rechaza el validador del motor y también se entrega el heurístico.
"""

import json
import logging
import threading
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from typing import Any, Protocol

from fivequestions.motor.aplicacion.generar import ContextoLLM
from fivequestions.motor.dominio.candidato import Candidato
from fivequestions.motor.dominio.plan import Franja, Plan
from fivequestions.motor.dominio.planificador import Clave, armar

VERSION_PROMPT = "prompt-2026-10-v1"
_logger = logging.getLogger("fivequestions.motor.llm")
_FRANJAS_DEL_DIA = (Franja.MANANA, Franja.ALMUERZO, Franja.TARDE)

INSTRUCCIONES = """Eres el planificador de FiveQuestions, que arma itinerarios por Valdivia.
Recibes en JSON el viaje, los candidatos y un plan de referencia que ya cumple todas las restricciones.
Los candidatos vienen ordenados de mejor a peor según el ranking del motor.
Solo puedes reordenar: cambia qué candidato va en cada franja si así el plan calza mejor con la actividad y el
motivo del viaje, o si así cada día queda en una misma zona.
Reglas:
- Usa solo ids de la lista de candidatos.
- Mantén exactamente las franjas del plan de referencia, sin agregar ni quitar franjas.
- La mañana y la tarde llevan una actividad o un atractivo; el almuerzo, gastronomía. El alojamiento es uno solo
  para todas las noches.
- No repitas una actividad ni un atractivo en el viaje.
- El costo total para el grupo no puede superar presupuesto_total. Cada servicio cuesta precio_por_persona por
  cada persona, y el alojamiento, además, por cada noche.
Responde solo con un objeto JSON con la misma forma que plan_de_referencia."""


@dataclass(frozen=True, slots=True)
class PedidoLLM:
    """Todo lo que sale hacia el LLM. `datos` es JSON con el viaje, los candidatos y el plan de referencia."""

    version_prompt: str
    instrucciones: str
    datos: str


@dataclass(frozen=True, slots=True)
class RespuestaLLM:
    texto: str
    costo_usd: float = 0.0


class ClienteLLM(Protocol):
    """Puerto hacia el modelo (ADR-02). El adaptador real depende del proveedor que se defina en #23."""

    def completar(self, pedido: PedidoLLM, *, tiempo_maximo_s: float) -> RespuestaLLM: ...


class LimiteDeGasto:
    """Tope de gasto en USD desde que arranca la API (arc42 §7).

    Se revisa antes de cada llamada: la que cruza el tope se cobra igual, y después de ella no se llama más. Con
    generaciones simultáneas, cada una puede partir antes de que se registre el costo de las otras, así que el
    exceso máximo es una llamada por generación en curso. El costo de una llamada no se conoce antes de hacerla.
    """

    def __init__(self, tope_usd: float) -> None:
        if tope_usd < 0:
            raise ValueError("el tope de gasto no puede ser negativo")
        self._tope = tope_usd
        self._gastado = 0.0
        self._candado = threading.Lock()

    @property
    def gastado(self) -> float:
        with self._candado:
            return self._gastado

    def disponible(self) -> bool:
        with self._candado:
            return self._gastado < self._tope

    def registrar(self, costo_usd: float) -> None:
        with self._candado:
            self._gastado += max(costo_usd, 0.0)


class RespuestaIlegible(Exception):
    """La respuesta del LLM no es una elección de candidatos para las franjas del plan de referencia."""

    def __init__(self, motivo: str) -> None:
        super().__init__(motivo)
        self.motivo = motivo


def _elegidos(plan: Plan) -> dict[str, Any]:
    estadia = next((i.candidato.id for i in plan.items if i.franja is Franja.ALOJAMIENTO), None)
    items = [
        {"dia": i.dia, "franja": i.franja.value, "id": i.candidato.id}
        for i in plan.items
        if i.franja is not Franja.ALOJAMIENTO
    ]
    return {"items": items, "alojamiento": estadia}


def armar_pedido(ordenados: Sequence[Candidato], contexto: ContextoLLM, heuristico: Plan) -> PedidoLLM:
    """El pedido lleva solo P1, P2, P3, P5, la duración y datos públicos del catálogo.

    No lleva los alérgenos, la accesibilidad ni la intensidad de los candidatos: junto con el filtro dirían algo de P4.
    Las categorías y los motivos son los del vocabulario público (P3 y P5), que no describen salud.
    """
    datos = {
        "viaje": {
            "dias": contexto.dias,
            "noches": contexto.noches,
            "personas": contexto.personas,
            "presupuesto_total": contexto.presupuesto_total,
            "actividad": contexto.actividad.value,
            "motivo": contexto.motivo.value,
        },
        "candidatos": [
            {
                "id": c.id,
                "tipo": c.tipo.value,
                "nombre": c.nombre,
                "zona": c.zona,
                "precio_por_persona": c.precio_por_persona,
                "categorias": sorted(x.value for x in c.categorias),
                "motivos": sorted(x.value for x in c.motivos),
            }
            for c in ordenados
        ],
        "plan_de_referencia": _elegidos(heuristico),
    }
    return PedidoLLM(VERSION_PROMPT, INSTRUCCIONES, json.dumps(datos, ensure_ascii=False, sort_keys=True))


def _json(texto: str) -> Any:
    """El primer objeto JSON del texto: algunos modelos lo envuelven en un bloque de código."""
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin < inicio:
        raise RespuestaIlegible("json")
    try:
        return json.loads(texto[inicio : fin + 1])
    except json.JSONDecodeError:
        raise RespuestaIlegible("json") from None


def interpretar(
    texto: str, por_id: Mapping[str, Candidato], heuristico: Plan
) -> tuple[dict[Clave, Candidato], Candidato | None]:
    """La elección del LLM por franja y su alojamiento. Exige las mismas franjas que el plan de referencia."""
    datos = _json(texto)
    if not isinstance(datos, dict) or not isinstance(datos.get("items"), list):
        raise RespuestaIlegible("forma")
    franjas = {f.value: f for f in _FRANJAS_DEL_DIA}
    eleccion: dict[Clave, Candidato] = {}
    for item in datos["items"]:
        if not isinstance(item, dict):
            raise RespuestaIlegible("forma")
        dia, franja, ident = item.get("dia"), item.get("franja"), item.get("id")
        if type(dia) is not int or not isinstance(franja, str) or franja not in franjas or not isinstance(ident, str):
            raise RespuestaIlegible("forma")
        if ident not in por_id:
            raise RespuestaIlegible("id-desconocido")
        clave = (dia, franjas[franja])
        if clave in eleccion:
            raise RespuestaIlegible("franja-repetida")
        eleccion[clave] = por_id[ident]
    alojamiento = datos.get("alojamiento")
    if alojamiento is not None and (not isinstance(alojamiento, str) or alojamiento not in por_id):
        raise RespuestaIlegible("id-desconocido")
    estadia = por_id[alojamiento] if alojamiento is not None else None
    esperadas = {(i.dia, i.franja) for i in heuristico.items if i.franja is not Franja.ALOJAMIENTO}
    con_estadia = any(i.franja is Franja.ALOJAMIENTO for i in heuristico.items)
    if set(eleccion) != esperadas or (estadia is not None) != con_estadia:
        raise RespuestaIlegible("franjas")
    return eleccion, estadia


class ProponenteLLM:
    """Implementa `Proponente` del motor con un `ClienteLLM`."""

    version = VERSION_PROMPT

    def __init__(self, cliente: ClienteLLM, *, tiempo_maximo_s: float, gasto: LimiteDeGasto) -> None:
        if tiempo_maximo_s <= 0:
            raise ValueError("el tiempo máximo del LLM debe ser positivo")
        self._cliente = cliente
        self._tiempo_maximo_s = tiempo_maximo_s
        self._gasto = gasto

    def proponer(self, ordenados: Sequence[Candidato], contexto: ContextoLLM, heuristico: Plan) -> Plan | None:
        if not self._gasto.disponible():
            _logger.warning("no se llama al LLM: se alcanzó el tope de gasto")
            return None
        respuesta = self._llamar(armar_pedido(ordenados, contexto, heuristico))
        if respuesta is None:
            return None
        try:
            eleccion, estadia = interpretar(respuesta.texto, {c.id: c for c in ordenados}, heuristico)
        except RespuestaIlegible as exc:
            _logger.warning("la respuesta del LLM no se pudo interpretar", extra={"motivo": exc.motivo})
            return None
        # Mismas franjas que el heurístico: los mismos avisos. Sin exclusiones: el motor las anota después.
        return replace(armar(eleccion, estadia, contexto), avisos=heuristico.avisos)

    def _completar(self, pedido: PedidoLLM) -> RespuestaLLM:
        respuesta = self._cliente.completar(pedido, tiempo_maximo_s=self._tiempo_maximo_s)
        self._gasto.registrar(respuesta.costo_usd)  # también si ya se cortó por tiempo: igual se cobra
        return respuesta

    def _llamar(self, pedido: PedidoLLM) -> RespuestaLLM | None:
        # El corte por tiempo no detiene el hilo: el adaptador real (#68) debe respetar su propio tiempo máximo.
        ejecutor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="llm")
        try:
            return ejecutor.submit(self._completar, pedido).result(timeout=self._tiempo_maximo_s)
        except TimeoutError:
            _logger.warning("el LLM no respondió a tiempo", extra={"tiempo_maximo_s": self._tiempo_maximo_s})
        except Exception as exc:  # cualquier falla del proveedor termina en el plan heurístico
            _logger.warning("el LLM falló", extra={"error": type(exc).__name__})
        finally:
            ejecutor.shutdown(wait=False, cancel_futures=True)
        return None
