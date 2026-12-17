from collections import Counter
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas


def registrar_venta(db: Session, datos: schemas.VentaCrear) -> models.Venta:
    """Registra una venta de forma atómica.

    - Agrupa ítems repetidos del mismo producto.
    - Bloquea las filas de los productos (SELECT ... FOR UPDATE) para evitar
      que dos ventas simultáneas vendan el mismo stock.
    - Valida que haya stock suficiente y descuenta las unidades.
    - Si algo falla, no se guarda nada (rollback).
    """
    if datos.cliente_id is not None and db.get(models.Cliente, datos.cliente_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cliente no encontrado")

    cantidades = Counter()
    for item in datos.items:
        cantidades[item.producto_id] += item.cantidad

    productos = {
        p.id: p
        for p in db.scalars(
            select(models.Producto)
            .where(models.Producto.id.in_(cantidades.keys()))
            .order_by(models.Producto.id)
            .with_for_update()
        )
    }

    faltantes = sorted(set(cantidades) - set(productos))
    if faltantes:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Productos no encontrados: {faltantes}")

    venta = models.Venta(cliente_id=datos.cliente_id)
    total = Decimal("0")

    try:
        for producto_id, cantidad in cantidades.items():
            producto = productos[producto_id]
            if not producto.activo:
                raise HTTPException(
                    status.HTTP_409_CONFLICT, f"El producto '{producto.nombre}' está inactivo"
                )
            if producto.stock < cantidad:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f"Stock insuficiente para '{producto.nombre}': "
                    f"disponible {producto.stock}, solicitado {cantidad}",
                )

            subtotal = producto.precio * cantidad
            producto.stock -= cantidad
            total += subtotal
            venta.items.append(
                models.ItemVenta(
                    producto_id=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                    subtotal=subtotal,
                )
            )

        venta.total = total
        db.add(venta)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(venta)
    return venta


def anular_venta(db: Session, venta_id: int) -> None:
    """Anula una venta y devuelve las unidades al stock.

    La venta no se borra: queda marcada con la fecha de anulación. Se bloquea su fila
    para que dos anulaciones simultáneas no repongan el stock dos veces.
    """
    try:
        venta = db.get(models.Venta, venta_id, with_for_update=True)
        if venta is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Venta no encontrada")
        if venta.anulada_en is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "La venta ya está anulada")

        # Mismo orden de bloqueo que al vender, para evitar bloqueos cruzados (deadlocks).
        for item in sorted(venta.items, key=lambda i: i.producto_id):
            producto = db.get(models.Producto, item.producto_id, with_for_update=True)
            producto.stock += item.cantidad
        venta.anulada_en = models.ahora_utc()
        db.commit()
    except Exception:
        db.rollback()
        raise
