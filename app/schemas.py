from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Categorías ----------
class CategoriaCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)


class CategoriaSalida(ORMModel):
    id: int
    nombre: str


# ---------- Productos ----------
class ProductoBase(BaseModel):
    sku: str = Field(min_length=2, max_length=40, examples=["TINTE-001"])
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=500)
    precio: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    categoria_id: int | None = None


class ProductoCrear(ProductoBase):
    stock: int = Field(default=0, ge=0)


class ProductoActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=500)
    precio: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    categoria_id: int | None = None
    activo: bool | None = None

    @field_validator("nombre", "precio", "activo")
    @classmethod
    def rechazar_null(cls, valor):
        """Estos campos se pueden omitir, pero no vaciar. Pydantic no valida los valores
        por defecto, así que acá solo llega un None si el cliente mandó null."""
        if valor is None:
            raise ValueError("No puede ser null. Para no modificarlo, no lo incluyas")
        return valor


class AjusteStock(BaseModel):
    """Movimiento manual de stock: positivo para ingresos, negativo para egresos."""

    cantidad: int = Field(description="Unidades a sumar (positivo) o restar (negativo)")
    motivo: str = Field(min_length=3, max_length=120, examples=["Ingreso de mercadería"])


class ProductoSalida(ORMModel):
    id: int
    sku: str
    nombre: str
    descripcion: str | None
    precio: Decimal
    stock: int
    activo: bool
    categoria_id: int | None
    creado_en: datetime


# ---------- Clientes ----------
class ClienteCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    email: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=40)


class ClienteSalida(ORMModel):
    id: int
    nombre: str
    email: str | None
    telefono: str | None
    creado_en: datetime


# ---------- Ventas ----------
class ItemVentaCrear(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)


class VentaCrear(BaseModel):
    cliente_id: int | None = None
    items: list[ItemVentaCrear] = Field(min_length=1)


class ItemVentaSalida(ORMModel):
    producto_id: int
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal


class VentaSalida(ORMModel):
    id: int
    cliente_id: int | None
    fecha: datetime
    total: Decimal
    estado: Literal["vigente", "anulada"]
    anulada_en: datetime | None
    items: list[ItemVentaSalida]


# ---------- Reportes ----------
class ResumenVentas(BaseModel):
    cantidad_ventas: int
    total_facturado: Decimal
    ticket_promedio: Decimal


class ProductoMasVendido(BaseModel):
    producto_id: int
    nombre: str
    unidades_vendidas: int
    total_facturado: Decimal


class VentasPorDia(BaseModel):
    dia: str
    cantidad_ventas: int
    total_facturado: Decimal
