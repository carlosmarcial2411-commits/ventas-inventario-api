from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, leída desde variables de entorno o un archivo .env."""

    app_name: str = "API de Ventas e Inventario"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ventas"
    stock_minimo_alerta: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def usar_driver_psycopg(cls, url: str) -> str:
        """Acepta URLs como las de Render o Heroku (postgres:// o postgresql://)
        y les indica a SQLAlchemy que use el driver psycopg 3."""
        for prefijo in ("postgres://", "postgresql://"):
            if url.startswith(prefijo):
                return "postgresql+psycopg://" + url.removeprefix(prefijo)
        return url


settings = Settings()
