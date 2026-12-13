from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.core.config import settings
from app.db import get_db

router = APIRouter(prefix="/productos", tags=["Productos"])


def _obtener_producto(db: Session, producto_id: int) -> models.Producto:
    producto = db.get(models.Producto, producto_id)
    if producto is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Producto no encontrado")
    return producto


def _validar_categoria(db: Session, categoria_id: int | None) -> None:
    if categoria_id is not None and db.get(models.Categoria, categoria_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Categoría no encontrada")


@router.post("", response_model=schemas.ProductoSalida, status_code=status.HTTP_201_CREATED)
def crear_producto(datos: schemas.ProductoCrear, db: Session = Depends(get_db)):
    if db.scalar(select(models.Producto).where(models.Producto.sku == datos.sku)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un producto con ese SKU")
    _validar_categoria(db, datos.categoria_id)
    producto = models.Producto(**datos.model_dump())
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto


@router.get("", response_model=list[schemas.ProductoSalida])
def listar_productos(
    buscar: str | None = Query(None, description="Busca por nombre o SKU"),
    categoria_id: int | None = None,
    solo_activos: bool = True,
    limite: int = Query(50, ge=1, le=200),
    desde: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    consulta = select(models.Producto)
    if buscar:
        patron = f"%{buscar}%"
        consulta = consulta.where(
            or_(models.Producto.nombre.ilike(patron), models.Producto.sku.ilike(patron))
        )
    if categoria_id is not None:
        consulta = consulta.where(models.Producto.categoria_id == categoria_id)
    if solo_activos:
        consulta = consulta.where(models.Producto.activo.is_(True))
    consulta = consulta.order_by(models.Producto.nombre).offset(desde).limit(limite)
    return db.scalars(consulta).all()


@router.get("/stock-bajo", response_model=list[schemas.ProductoSalida])
def productos_con_stock_bajo(
    umbral: int = Query(settings.stock_minimo_alerta, ge=0),
    db: Session = Depends(get_db),
):
    """Productos activos con stock menor o igual al umbral (para reponer)."""
    consulta = (
        select(models.Producto)
        .where(models.Producto.activo.is_(True), models.Producto.stock <= umbral)
        .order_by(models.Producto.stock)
    )
    return db.scalars(consulta).all()


@router.get("/{producto_id}", response_model=schemas.ProductoSalida)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    return _obtener_producto(db, producto_id)


@router.patch("/{producto_id}", response_model=schemas.ProductoSalida)
def actualizar_producto(
    producto_id: int, datos: schemas.ProductoActualizar, db: Session = Depends(get_db)
):
    producto = _obtener_producto(db, producto_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "categoria_id" in cambios:
        _validar_categoria(db, cambios["categoria_id"])
    for campo, valor in cambios.items():
        setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto


@router.post("/{producto_id}/stock", response_model=schemas.ProductoSalida)
def ajustar_stock(producto_id: int, ajuste: schemas.AjusteStock, db: Session = Depends(get_db)):
    """Ingreso o egreso manual de mercadería. El stock nunca queda negativo."""
    producto = db.get(models.Producto, producto_id, with_for_update=True)
    if producto is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Producto no encontrado")
    nuevo_stock = producto.stock + ajuste.cantidad
    if nuevo_stock < 0:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"El ajuste dejaría el stock en negativo (stock actual: {producto.stock})",
        )
    producto.stock = nuevo_stock
    db.commit()
    db.refresh(producto)
    return producto


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def desactivar_producto(producto_id: int, db: Session = Depends(get_db)):
    """Baja lógica: el producto se marca como inactivo para conservar el historial de ventas."""
    producto = _obtener_producto(db, producto_id)
    producto.activo = False
    db.commit()
