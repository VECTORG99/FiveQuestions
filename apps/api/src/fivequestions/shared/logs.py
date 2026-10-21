"""Logs estructurados en JSON con identificador de solicitud (ERR-02).

Nunca se registran cuerpos de solicitud ni cadenas de consulta: el log de cada solicitud
lleva método, ruta, estado y duración. Así ningún dato del perfil, P4 incluida, llega a los logs.
"""

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

request_id_actual: ContextVar[str] = ContextVar("request_id", default="-")

_RE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_CAMPOS_EXTRA = ("metodo", "ruta", "estado", "duracion_ms")
_logger_solicitudes = logging.getLogger("fivequestions.solicitud")


class FormatoJSON(logging.Formatter):
    """Una línea JSON por registro."""

    def format(self, record: logging.LogRecord) -> str:
        datos: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(timespec="milliseconds"),
            "nivel": record.levelname,
            "logger": record.name,
            "mensaje": record.getMessage(),
            "request_id": getattr(record, "request_id", request_id_actual.get()),
        }
        for campo in _CAMPOS_EXTRA:
            if hasattr(record, campo):
                datos[campo] = getattr(record, campo)
        if record.exc_info:
            datos["error"] = self.formatException(record.exc_info)
        return json.dumps(datos, ensure_ascii=False)


class _FiltroRequestId(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_actual.get()
        return True


def configurar_logs(nivel: str) -> None:
    """Deja un único handler JSON en stdout para la API, uvicorn incluido."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(FormatoJSON())
    handler.addFilter(_FiltroRequestId())
    raiz = logging.getLogger()
    raiz.handlers[:] = [handler]
    raiz.setLevel(nivel.upper())
    for nombre in ("uvicorn", "uvicorn.error"):
        logging.getLogger(nombre).handlers[:] = []
        logging.getLogger(nombre).propagate = True
    # El registro de acceso lo hace MiddlewareSolicitud, sin cadena de consulta.
    logging.getLogger("uvicorn.access").disabled = True


def request_id_valido(valor: str | None) -> str:
    """Reusa el X-Request-ID entrante si es seguro; si no, genera uno nuevo."""
    if valor and _RE_REQUEST_ID.match(valor):
        return valor
    return uuid.uuid4().hex


class MiddlewareSolicitud:
    """Asigna un request_id, lo devuelve en X-Request-ID y registra cada solicitud."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        entrante = next((v.decode("latin-1") for k, v in scope["headers"] if k == b"x-request-id"), None)
        request_id = request_id_valido(entrante)
        token = request_id_actual.set(request_id)
        inicio = time.perf_counter()
        estado = 500

        async def enviar(mensaje: Message) -> None:
            nonlocal estado
            if mensaje["type"] == "http.response.start":
                estado = mensaje["status"]
                mensaje.setdefault("headers", [])
                mensaje["headers"] = [*mensaje["headers"], (b"x-request-id", request_id.encode("latin-1"))]
            await send(mensaje)

        try:
            await self.app(scope, receive, enviar)
        finally:
            _logger_solicitudes.info(
                "solicitud",
                extra={
                    "metodo": scope["method"],
                    "ruta": scope["path"],
                    "estado": estado,
                    "duracion_ms": round((time.perf_counter() - inicio) * 1000, 1),
                },
            )
            request_id_actual.reset(token)
