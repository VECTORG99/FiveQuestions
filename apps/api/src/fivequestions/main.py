"""Raíz de composición: arma la aplicación FastAPI y conecta los módulos.

Es el único lugar que conoce los adaptadores de todos los módulos. Se levanta con
`uvicorn --factory fivequestions.main:create_app`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fivequestions import __version__
from fivequestions.cuestionario.adaptadores import http as cuestionario_http
from fivequestions.shared import health
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import crear_engine
from fivequestions.shared.logs import MiddlewareSolicitud, configurar_logs


def create_app(configuracion: Configuracion | None = None) -> FastAPI:
    config = configuracion or Configuracion()  # database_url llega por entorno
    configurar_logs(config.log_level)

    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = crear_engine(config.database_url)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="FiveQuestions API",
        version=__version__,
        description="Cuestionario de cinco preguntas e itinerarios por día para Valdivia.",
        lifespan=ciclo_de_vida,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origenes_cors,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(MiddlewareSolicitud)
    app.include_router(health.router)
    app.include_router(cuestionario_http.router)
    return app
