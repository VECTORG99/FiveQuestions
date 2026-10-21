"""Configuración de la API desde variables de entorno (los nombres están en `.env.example`)."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Variables de entorno de la API. Las vacías se tratan como no definidas."""

    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)

    database_url: str = Field(description="URL de PostgreSQL, por ejemplo postgresql+psycopg://usuario@host:5432/base")
    log_level: str = Field(default="INFO", description="Nivel de log: DEBUG, INFO, WARNING o ERROR")
    api_cors_origins: str = Field(default="", description="Orígenes permitidos para CORS, separados por coma")

    @property
    def origenes_cors(self) -> list[str]:
        return [origen.strip() for origen in self.api_cors_origins.split(",") if origen.strip()]
