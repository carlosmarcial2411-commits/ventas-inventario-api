from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db
from app.fechas import DiaOInstante, filtrar_por_fecha
from app.services.ventas import anular_venta, registrar_venta

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.post("", response_model=schemas.VentaSalida, status_code=status.HTTP_201_CREATED)
def crear_venta(datos: schemas.VentaCrear, db: Session = Depends(get_db)):
    """Registra una venta, valida el stock y lo descuenta en una sola transacción."""
    return registrar_venta(db, datos)


@router.get("", response_model=list[schemas.VentaSalida])
def listar_ventas(
    fecha_desde: DiaOInstante | None = None,
    fecha_hasta: DiaOInstante | None = None,
    incluir_anuladas: bool = False,
    limite: int = Query(50, ge=1, le=200),
    desde: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lista las ventas. Un día sin hora en `fecha_hasta` se incluye completo."""
    consulta = filtrar_por_fecha(select(models.Venta), fecha_desde, fecha_hasta)
    if not incluir_anuladas:
        consulta = consulta.where(models.Venta.anulada_en.is_(None))
    consulta = consulta.order_by(models.Venta.fecha.desc()).offset(desde).limit(limite)
    return db.scalars(consulta).all()


@router.get("/{venta_id}", response_model=schemas.VentaSalida)
def obtener_venta(venta_id: int, db: Session = Depends(get_db)):
    venta = db.get(models.Venta, venta_id)
    if venta is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Venta no encontrada")
    return venta


@router.delete("/{venta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_venta(venta_id: int, db: Session = Depends(get_db)):
    """Anula una venta y repone el stock de sus productos. La venta queda registrada."""
    anular_venta(db, venta_id)
