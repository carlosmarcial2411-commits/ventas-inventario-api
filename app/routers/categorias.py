from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db

router = APIRouter(prefix="/categorias", tags=["Categorías"])


@router.post("", response_model=schemas.CategoriaSalida, status_code=status.HTTP_201_CREATED)
def crear_categoria(datos: schemas.CategoriaCrear, db: Session = Depends(get_db)):
    existe = db.scalar(select(models.Categoria).where(models.Categoria.nombre == datos.nombre))
    if existe:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una categoría con ese nombre")
    categoria = models.Categoria(nombre=datos.nombre)
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


@router.get("", response_model=list[schemas.CategoriaSalida])
def listar_categorias(db: Session = Depends(get_db)):
    return db.scalars(select(models.Categoria).order_by(models.Categoria.nombre)).all()
