from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.db import Base, engine
from app.routers import categorias, clientes, productos, reportes, ventas


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Crea las tablas al iniciar. En un proyecto más grande esto se haría con migraciones (Alembic).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "API REST para gestionar el catálogo, el stock, los clientes y las ventas de un comercio, "
        "con reportes de facturación y productos más vendidos."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(categorias.router)
app.include_router(productos.router)
app.include_router(clientes.router)
app.include_router(ventas.router)
app.include_router(reportes.router)


@app.get("/health", tags=["Estado"])
def health():
    return {"status": "ok"}
