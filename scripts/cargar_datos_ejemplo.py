"""Carga datos de ejemplo para probar la API rápidamente.

Uso:
    python -m scripts.cargar_datos_ejemplo
    docker compose exec api python -m scripts.cargar_datos_ejemplo
"""

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app import models, schemas
from app.db import Base, SessionLocal, engine
from app.services.ventas import registrar_venta

CATALOGO = {
    "Cuidado capilar": [
        ("SHAMP-001", "Shampoo profesional 1 L", "8500.00", 40),
        ("ACOND-001", "Acondicionador profesional 1 L", "8900.00", 35),
        ("MASC-001", "Máscara de hidratación 500 g", "12400.00", 20),
    ],
    "Coloración": [
        ("TINTE-001", "Tinte permanente rubio claro", "4200.00", 60),
        ("TINTE-002", "Tinte permanente castaño", "4200.00", 55),
        ("OXI-020", "Oxidante 20 vol. 1 L", "3100.00", 4),
    ],
    "Herramientas": [
        ("SEC-001", "Secador profesional 2200 W", "95000.00", 6),
        ("PLANCHA-01", "Plancha de titanio", "78000.00", 3),
    ],
}

CLIENTES = [
    ("Peluquería Estilo Sur", "estilosur@ejemplo.com"),
    ("Barbería Don Mario", "donmario@ejemplo.com"),
    ("Laura Gómez", "laura.gomez@ejemplo.com"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(models.Producto).limit(1)):
            print("La base ya tiene datos; no se cargó nada.")
            return

        productos = []
        for nombre_categoria, items in CATALOGO.items():
            categoria = models.Categoria(nombre=nombre_categoria)
            db.add(categoria)
            for sku, nombre, precio, stock in items:
                productos.append(
                    models.Producto(
                        sku=sku,
                        nombre=nombre,
                        precio=Decimal(precio),
                        stock=stock,
                        categoria=categoria,
                    )
                )
        db.add_all(productos)
        clientes = [models.Cliente(nombre=n, email=e) for n, e in CLIENTES]
        db.add_all(clientes)
        db.commit()

        random.seed(42)
        vendibles = [p for p in productos if p.stock > 10]
        for dias_atras in range(14, 0, -1):
            for _ in range(random.randint(1, 3)):
                elegidos = random.sample(vendibles, k=random.randint(1, 3))
                cliente = random.choice(clientes + [None])
                venta = registrar_venta(
                    db,
                    schemas.VentaCrear(
                        cliente_id=cliente.id if cliente else None,
                        items=[
                            schemas.ItemVentaCrear(producto_id=p.id, cantidad=random.randint(1, 2))
                            for p in elegidos
                        ],
                    ),
                )
                venta.fecha = datetime.now(UTC) - timedelta(days=dias_atras)
                db.commit()

        print(f"Listo: {len(productos)} productos, {len(clientes)} clientes y ventas de 14 días.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
