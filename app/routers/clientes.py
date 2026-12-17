from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.post("", response_model=schemas.ClienteSalida, status_code=status.HTTP_201_CREATED)
def crear_cliente(datos: schemas.ClienteCrear, db: Session = Depends(get_db)):
    if datos.email and db.scalar(select(models.Cliente).where(models.Cliente.email == datos.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un cliente con ese email")
    cliente = models.Cliente(**datos.model_dump())
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return cliente


@router.get("", response_model=list[schemas.ClienteSalida])
def listar_clientes(
    limite: int = Query(50, ge=1, le=200),
    desde: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    consulta = select(models.Cliente).order_by(models.Cliente.nombre).offset(desde).limit(limite)
    return db.scalars(consulta).all()


@router.get("/{cliente_id}", response_model=schemas.ClienteSalida)
def obtener_cliente(cliente_id: int, db: Session = Depends(get_db)):
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cliente no encontrado")
    return cliente


@router.get("/{cliente_id}/ventas", response_model=list[schemas.VentaSalida])
def historial_de_compras(
    cliente_id: int, incluir_anuladas: bool = False, db: Session = Depends(get_db)
):
    if db.get(models.Cliente, cliente_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cliente no encontrado")
    consulta = (
        select(models.Venta)
        .where(models.Venta.cliente_id == cliente_id)
        .order_by(models.Venta.fecha.desc())
    )
    if not incluir_anuladas:
        consulta = consulta.where(models.Venta.anulada_en.is_(None))
    return db.scalars(consulta).all()
