"""Raíz de composición: arma la aplicación FastAPI y conecta los módulos.

Es el único lugar que conoce los adaptadores de todos los módulos. Se levanta con
`uvicorn --factory fivequestions.main:create_app`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fivequestions import __version__
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.consulta import ConsultarCatalogo
from fivequestions.cuestionario.adaptadores import http as cuestionario_http
from fivequestions.itinerario.adaptadores import http as itinerario_http
from fivequestions.itinerario.adaptadores.repositorio_sql import RepositorioItinerariosSQL
from fivequestions.itinerario.aplicacion.servicio import DesactualizarItinerarios, ServicioItinerarios
from fivequestions.motor.aplicacion.generar import GenerarPlan
from fivequestions.perfil.adaptadores import http as perfil_http
from fivequestions.perfil.adaptadores.auditoria_sql import RegistroDeLecturasSQL
from fivequestions.perfil.adaptadores.cifrado import CifradorAESGCM
from fivequestions.perfil.adaptadores.repositorio_sql import RepositorioPerfilesSQL
from fivequestions.perfil.aplicacion.servicio import ServicioPerfiles
from fivequestions.shared import errores, health
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import crear_engine
from fivequestions.shared.logs import MiddlewareSolicitud, configurar_logs


def create_app(configuracion: Configuracion | None = None) -> FastAPI:
    config = configuracion or Configuracion()  # database_url llega por entorno
    configurar_logs(config.log_level)
    clave = config.p4_encryption_key.get_secret_value() if config.p4_encryption_key else None
    cifrador = CifradorAESGCM.desde_entorno(clave)  # sin clave válida, la API no arranca

    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
        engine = crear_engine(config.database_url)
        app.state.engine = engine
        itinerarios = RepositorioItinerariosSQL(engine)
        perfiles = ServicioPerfiles(
            RepositorioPerfilesSQL(engine),
            cifrador,
            RegistroDeLecturasSQL(engine),
            al_editar=[DesactualizarItinerarios(itinerarios)],  # editar deja desactualizados los anteriores (#31)
        )
        motor = GenerarPlan(ConsultarCatalogo(RepositorioCatalogoSQL(engine)))  # con el LLM apagado (ADR-02)
        app.state.perfiles = perfiles
        app.state.itinerarios = ServicioItinerarios(itinerarios, perfiles, motor)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="FiveQuestions API",
        version=__version__,
        description=(
            "Cuestionario de cinco preguntas e itinerarios por día para Valdivia. Los errores de la API siguen un "
            "formato común (`RespuestaError`) en español y nunca repiten lo enviado; `/health` reporta estado con "
            "`EstadoServicio`. El perfil es anónimo: su token se "
            "entrega una vez al crearlo y se envía como `Authorization: Bearer <token>`."
        ),
        openapi_tags=[
            {"name": "plataforma", "description": "Estado del servicio y de su base de datos."},
            {
                "name": "cuestionario",
                "description": "La duración del viaje y las preguntas P1 a P5, con sus alternativas.",
            },
            {
                "name": "perfil",
                "description": "Perfil de viaje anónimo: respuestas versionadas y P4 cifrada (ADR-03, ADR-08).",
            },
            {
                "name": "itinerario",
                "description": "Itinerarios por día generados desde el perfil, con costo y «por qué» en cada ítem.",
            },
        ],
        lifespan=ciclo_de_vida,
    )
    # El último middleware que se agrega queda por fuera. CORS va por fuera de MiddlewareSolicitud para que también el
    # 500 que arma ese middleware lleve sus cabeceras: si no, el navegador no deja leer el mensaje ni el identificador
    # (#38). Las solicitudes preflight las responde CORS y no pasan por el registro de solicitudes.
    app.add_middleware(MiddlewareSolicitud)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origenes_cors,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.include_router(health.router)
    app.include_router(cuestionario_http.router)
    app.include_router(perfil_http.router)
    app.include_router(itinerario_http.router)
    errores.instalar(app)
    return app
