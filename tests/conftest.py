import os

# Por defecto los tests usan SQLite en memoria (no hace falta tener PostgreSQL corriendo).
# Para correrlos contra PostgreSQL: TEST_DATABASE_URL=postgresql+psycopg://... pytest
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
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
