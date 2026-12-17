from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db
from app.fechas import DiaOInstante, dia_local, filtrar_por_fecha

router = APIRouter(prefix="/reportes", tags=["Reportes"])

DOS_DECIMALES = Decimal("0.01")


def _ventas_del_periodo(
    consulta: Select, desde: DiaOInstante | None, hasta: DiaOInstante | None
) -> Select:
    """Filtra por fecha y deja afuera las ventas anuladas, que no son facturación."""
    return filtrar_por_fecha(consulta, desde, hasta).where(models.Venta.anulada_en.is_(None))


@router.get("/resumen", response_model=schemas.ResumenVentas)
def resumen_de_ventas(
    desde: DiaOInstante | None = None,
    hasta: DiaOInstante | None = None,
    db: Session = Depends(get_db),
):
    """Cantidad de ventas, total facturado y ticket promedio en un período."""
    consulta = _ventas_del_periodo(
        select(func.count(models.Venta.id), func.coalesce(func.sum(models.Venta.total), 0)),
        desde,
        hasta,
    )
    cantidad, total = db.execute(consulta).one()
    total = Decimal(total).quantize(DOS_DECIMALES)
    promedio = (total / cantidad).quantize(DOS_DECIMALES) if cantidad else Decimal("0.00")
    return schemas.ResumenVentas(
        cantidad_ventas=cantidad, total_facturado=total, ticket_promedio=promedio
    )


@router.get("/productos-mas-vendidos", response_model=list[schemas.ProductoMasVendido])
def productos_mas_vendidos(
    desde: DiaOInstante | None = None,
    hasta: DiaOInstante | None = None,
    limite: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    unidades = func.sum(models.ItemVenta.cantidad).label("unidades")
    consulta = (
        select(
            models.Producto.id,
            models.Producto.nombre,
            unidades,
            func.sum(models.ItemVenta.subtotal).label("facturado"),
        )
        .join(models.ItemVenta, models.ItemVenta.producto_id == models.Producto.id)
        .join(models.Venta, models.Venta.id == models.ItemVenta.venta_id)
        .group_by(models.Producto.id, models.Producto.nombre)
        .order_by(unidades.desc())
        .limit(limite)
    )
    consulta = _ventas_del_periodo(consulta, desde, hasta)
    return [
        schemas.ProductoMasVendido(
            producto_id=fila.id,
            nombre=fila.nombre,
            unidades_vendidas=fila.unidades,
            total_facturado=Decimal(fila.facturado).quantize(DOS_DECIMALES),
        )
        for fila in db.execute(consulta)
    ]


@router.get("/ventas-por-dia", response_model=list[schemas.VentasPorDia])
def ventas_por_dia(
    desde: DiaOInstante | None = None,
    hasta: DiaOInstante | None = None,
    db: Session = Depends(get_db),
):
    dia = dia_local(models.Venta.fecha).label("dia")
    consulta = _ventas_del_periodo(
        select(dia, func.count(models.Venta.id), func.sum(models.Venta.total))
        .group_by(dia)
        .order_by(dia),
        desde,
        hasta,
    )
    return [
        schemas.VentasPorDia(
            dia=str(fila[0]),
            cantidad_ventas=fila[1],
            total_facturado=Decimal(fila[2]).quantize(DOS_DECIMALES),
        )
        for fila in db.execute(consulta)
    ]
