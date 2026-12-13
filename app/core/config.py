from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, leída desde variables de entorno o un archivo .env."""

    app_name: str = "API de Ventas e Inventario"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ventas"
    stock_minimo_alerta: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
