"""Configuración de la API desde variables de entorno (los nombres están en `.env.example`)."""

from pydantic import Field, SecretStr, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

NIVELES_DE_LOG = ("DEBUG", "INFO", "WARNING", "ERROR")
# Proveedores del LLM con adaptador real. Ninguno todavía: el proveedor se define en #23.
PROVEEDORES_LLM: tuple[str, ...] = ()


class Configuracion(BaseSettings):
    """Variables de entorno de la API. Las vacías se tratan como no definidas."""

    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)

    database_url: str = Field(description="URL de PostgreSQL, por ejemplo postgresql+psycopg://usuario@host:5432/base")
    log_level: str = Field(default="INFO", description="Nivel de log: DEBUG, INFO, WARNING o ERROR")
    api_cors_origins: str = Field(default="", description="Orígenes permitidos para CORS, separados por coma")
    p4_encryption_key: SecretStr | None = Field(
        default=None, description="Clave de cifrado de P4: 32 bytes en base64url que viven fuera de la base (ADR-03)"
    )
    llm_provider: str | None = Field(default=None, description="Proveedor del LLM opcional; se define en #23")
    llm_api_key: SecretStr | None = Field(default=None, description="Clave del proveedor del LLM, si la pide")
    llm_timeout_seconds: float = Field(
        default=8.0, gt=0, le=30, description="Tiempo máximo de cada llamada al LLM, en segundos (ADR-05)"
    )
    llm_max_cost_usd: float | None = Field(
        default=None, ge=0, description="Tope de gasto del LLM en USD desde que arranca la API (ADR-02)"
    )
    # Va después de los demás campos del LLM: su validación los revisa.
    llm_enabled: bool = Field(
        default=False, description="Activa el LLM opcional (ADR-02). Apagado, el motor no hace llamadas externas"
    )

    @field_validator("log_level")
    @classmethod
    def _nivel_valido(cls, valor: str) -> str:
        nivel = valor.strip().upper()
        if nivel not in NIVELES_DE_LOG:
            raise ValueError(f"LOG_LEVEL debe ser {', '.join(NIVELES_DE_LOG)}; vale «{valor}»")
        return nivel

    @field_validator("llm_enabled")
    @classmethod
    def _llm_completo(cls, activo: bool, info: ValidationInfo) -> bool:
        # Un validador de campo, y no del modelo, para que el error no repita la URL de la base ni otras claves.
        if not activo:
            return activo
        if info.data.get("llm_max_cost_usd") is None:
            raise ValueError("con LLM_ENABLED activo hay que definir LLM_MAX_COST_USD (ADR-02)")
        proveedor = info.data.get("llm_provider")
        if not proveedor:
            raise ValueError("con LLM_ENABLED activo hay que definir LLM_PROVIDER")
        if proveedor not in PROVEEDORES_LLM:
            raise ValueError(
                "LLM_PROVIDER no tiene un adaptador implementado, así que el LLM no se puede activar todavía "
                "(el proveedor se define en #23)"
            )
        return activo

    @property
    def origenes_cors(self) -> list[str]:
        return [origen.strip() for origen in self.api_cors_origins.split(",") if origen.strip()]
