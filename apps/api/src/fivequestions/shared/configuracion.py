"""Configuración de la API desde variables de entorno (los nombres están en `.env.example`)."""

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

NIVELES_DE_LOG = ("DEBUG", "INFO", "WARNING", "ERROR")


class Configuracion(BaseSettings):
    """Variables de entorno de la API. Las vacías se tratan como no definidas."""

    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)

    database_url: str = Field(description="URL de PostgreSQL, por ejemplo postgresql+psycopg://usuario@host:5432/base")
    log_level: str = Field(default="INFO", description="Nivel de log: DEBUG, INFO, WARNING o ERROR")
    api_cors_origins: str = Field(default="", description="Orígenes permitidos para CORS, separados por coma")
    p4_encryption_key: SecretStr | None = Field(
        default=None, description="Clave de cifrado de P4: 32 bytes en base64url que viven fuera de la base (ADR-03)"
    )

    @field_validator("log_level")
    @classmethod
    def _nivel_valido(cls, valor: str) -> str:
        nivel = valor.strip().upper()
        if nivel not in NIVELES_DE_LOG:
            raise ValueError(f"LOG_LEVEL debe ser {', '.join(NIVELES_DE_LOG)}; vale «{valor}»")
        return nivel

    @property
    def origenes_cors(self) -> list[str]:
        return [origen.strip() for origen in self.api_cors_origins.split(",") if origen.strip()]
