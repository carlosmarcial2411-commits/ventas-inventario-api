import os
from datetime import UTC, datetime

# Por defecto los tests usan SQLite en memoria (no hace falta tener PostgreSQL corriendo).
# Para correrlos contra PostgreSQL: TEST_DATABASE_URL=postgresql+psycopg://... pytest
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def producto(client):
    def _crear(sku="PROD-1", nombre="Shampoo profesional", precio="1500.00", stock=10):
        r = client.post(
            "/productos", json={"sku": sku, "nombre": nombre, "precio": precio, "stock": stock}
        )
        assert r.status_code == 201, r.text
        return r.json()

    return _crear


@pytest.fixture()
def vender_el(client, producto):
    """Registra una venta y le cambia la fecha, para probar filtros y reportes."""
    p = producto(sku="FECHA-1", precio="100", stock=100)

    def _vender(fecha_iso: str):
        venta = client.post(
            "/ventas", json={"items": [{"producto_id": p["id"], "cantidad": 1}]}
        ).json()
        with SessionLocal() as db:
            db.get(models.Venta, venta["id"]).fecha = datetime.fromisoformat(fecha_iso).astimezone(
                UTC
            )
            db.commit()
        return venta

    return _vender
