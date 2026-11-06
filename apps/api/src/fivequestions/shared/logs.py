"""Logs estructurados en JSON con identificador de solicitud (ERR-02).

Nunca se registran cuerpos de solicitud ni cadenas de consulta: el log de cada solicitud
lleva método, ruta, estado y duración. Así ningún dato del perfil, P4 incluida, llega a los logs.
"""

import json
import logging
import re
import sys
import time
import traceback
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Sin solicitud en curso (por ejemplo, fuera del middleware), el identificador no existe.
SIN_REQUEST_ID = "-"
request_id_actual: ContextVar[str] = ContextVar("request_id", default=SIN_REQUEST_ID)


def request_id_o_ninguno() -> str | None:
    """El identificador de la solicitud en curso, o None si no hay ninguna."""
    return request_id_actual.get() if request_id_actual.get() != SIN_REQUEST_ID else None


_RE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_CAMPOS_EXTRA = ("metodo", "ruta", "estado", "duracion_ms")
_logger_solicitudes = logging.getLogger("fivequestions.solicitud")
_logger_errores = logging.getLogger("fivequestions.error")
_NOMBRE_HANDLER = "fivequestions-json"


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
        if record.exc_info and record.exc_info[0] is not None:
            # Solo el tipo y la traza: el mensaje de una excepción puede traer datos de la solicitud (P4 incluida).
            tipo, _, tb = record.exc_info
            datos["error"] = {"tipo": tipo.__name__, "traza": "".join(traceback.format_tb(tb)).rstrip()}
        return json.dumps(datos, ensure_ascii=False)


_fabrica_original = logging.getLogRecordFactory()


def _fabrica_con_request_id(*args: Any, **kwargs: Any) -> logging.LogRecord:
    """Cada registro nace con el request_id de la solicitud en curso, lo capture quien lo capture."""
    record = _fabrica_original(*args, **kwargs)
    record.request_id = request_id_actual.get()
    return record


def configurar_logs(nivel: str) -> None:
    """Deja un único handler JSON en stdout para la API, uvicorn incluido."""
    logging.setLogRecordFactory(_fabrica_con_request_id)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(FormatoJSON())
    handler.set_name(_NOMBRE_HANDLER)
    raiz = logging.getLogger()
    # Reemplaza solo el handler propio: los demás (por ejemplo, el de caplog en las pruebas) se conservan.
    raiz.handlers[:] = [h for h in raiz.handlers if h.get_name() != _NOMBRE_HANDLER]
    raiz.addHandler(handler)
    # SQLAlchemy registra las sentencias con sus parámetros desde INFO: nunca en estos logs (ERR-02).
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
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
        iniciada = False

        async def enviar(mensaje: Message) -> None:
            nonlocal estado, iniciada
            if mensaje["type"] == "http.response.start":
                iniciada = True
                estado = mensaje["status"]
                mensaje["headers"] = [*mensaje.get("headers", []), (b"x-request-id", request_id.encode("latin-1"))]
            await send(mensaje)

        try:
            await self.app(scope, receive, enviar)
        except Exception:
            # Un error no controlado: se registra con su request_id y el turista recibe un 500 claro (ERR-01).
            _logger_errores.exception("error no controlado")
            if iniciada:
                raise
            await _responder_500(enviar, request_id)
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


def _cuerpo_500(request_id: str) -> bytes:
    """El mismo formato de `RespuestaError` (errores.py), armado aquí porque el middleware no pasa por FastAPI."""
    error = {
        "codigo": "error_interno",
        "mensaje": "Tuvimos un problema inesperado. Intenta de nuevo en unos minutos.",
        "detalles": [],
        "id_solicitud": request_id,
    }
    return json.dumps({"error": error}, ensure_ascii=False).encode("utf-8")


async def _responder_500(enviar: Send, request_id: str) -> None:
    await enviar(
        {
            "type": "http.response.start",
            "status": 500,
            "headers": [(b"content-type", b"application/json; charset=utf-8")],
        }
    )
    await enviar({"type": "http.response.body", "body": _cuerpo_500(request_id)})
