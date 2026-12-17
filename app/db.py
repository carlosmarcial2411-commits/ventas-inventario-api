from collections.abc import Generator
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings


class Base(DeclarativeBase):
    pass


if settings.database_url.startswith("sqlite"):
    # SQLite (usado en los tests): una sola conexión compartida entre hilos.
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    def _timezone(zona: str, fecha: str | None) -> str | None:
        """Imita a timezone() de PostgreSQL, que SQLite no tiene."""
        if fecha is None:
            return None
        utc = datetime.fromisoformat(fecha).replace(tzinfo=UTC)
        return utc.astimezone(ZoneInfo(zona)).strftime("%Y-%m-%d %H:%M:%S")

    @event.listens_for(engine, "connect")
    def _registrar_funciones(conexion, _):
        conexion.create_function("timezone", 2, _timezone, deterministic=True)

else:
    engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def preparar_base() -> None:
    """Crea las tablas que falten y actualiza las bases creadas con la versión 1.0.

    create_all() no modifica tablas existentes, así que la columna agregada en la 1.1
    se suma a mano. Al incorporar Alembic, esto pasa a ser una migración.
    """
    Base.metadata.create_all(bind=engine)
    columnas = {columna["name"] for columna in inspect(engine).get_columns("ventas")}
    if "anulada_en" not in columnas:
        with engine.begin() as conexion:
            conexion.execute(
                text("ALTER TABLE ventas ADD COLUMN anulada_en TIMESTAMP WITH TIME ZONE")
            )


def get_db() -> Generator[Session, None, None]:
    """Dependencia de FastAPI: abre una sesión por request y la cierra al terminar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
