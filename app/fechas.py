"""Fechas en la hora del comercio.

La base guarda todo en UTC, pero un "día" de ventas es el día local del comercio:
una venta de las 22:30 en Argentina ya es del día siguiente en UTC.
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import BeforeValidator
from sqlalchemy import ColumnElement, Select, func

from app import models
from app.core.config import settings


def _distinguir_dia(valor: object) -> object:
    """Separa "2026-12-15" (un día entero) de "2026-12-15T00:00:00" (un instante)."""
    if isinstance(valor, str):
        try:
            return datetime.strptime(valor, "%Y-%m-%d").date()
        except ValueError:
            pass  # No es un día solo: Pydantic lo valida como fecha con hora.
    return valor


DiaOInstante = Annotated[datetime | date, BeforeValidator(_distinguir_dia)]


def _a_utc(momento: datetime) -> datetime:
    """Pasa a UTC. Si no trae zona horaria, se entiende como hora local del comercio."""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=ZoneInfo(settings.zona_horaria))
    return momento.astimezone(UTC)


def _inicio_del_dia(dia: date) -> datetime:
    return _a_utc(datetime.combine(dia, time.min))


def filtrar_por_fecha(
    consulta: Select, desde: DiaOInstante | None, hasta: DiaOInstante | None
) -> Select:
    """Filtra ventas por fecha. Si `hasta` es un día sin hora, ese día entra completo."""
    if isinstance(desde, datetime):
        consulta = consulta.where(models.Venta.fecha >= _a_utc(desde))
    elif desde is not None:
        consulta = consulta.where(models.Venta.fecha >= _inicio_del_dia(desde))

    if isinstance(hasta, datetime):
        consulta = consulta.where(models.Venta.fecha <= _a_utc(hasta))
    elif hasta is not None:
        consulta = consulta.where(models.Venta.fecha < _inicio_del_dia(hasta + timedelta(days=1)))
    return consulta


def dia_local(columna: ColumnElement) -> ColumnElement:
    """Día de una fecha en la hora del comercio, para agrupar en los reportes."""
    return func.date(func.timezone(settings.zona_horaria, columna))
