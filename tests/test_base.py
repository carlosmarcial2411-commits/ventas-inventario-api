import pytest
from sqlalchemy import inspect, text

from app.core.config import Settings
from app.db import engine, preparar_base


def test_actualiza_una_base_de_la_version_anterior(client, producto):
    a = producto(stock=5)
    venta = client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 1}]}).json()
    with engine.begin() as conexion:
        conexion.execute(text("ALTER TABLE ventas DROP COLUMN anulada_en"))

    preparar_base()
    preparar_base()  # Se puede correr más de una vez

    assert "anulada_en" in {c["name"] for c in inspect(engine).get_columns("ventas")}
    assert client.get(f"/ventas/{venta['id']}").json()["estado"] == "vigente"


def test_zona_horaria_invalida_corta_al_iniciar():
    with pytest.raises(ValueError, match="Zona horaria desconocida"):
        Settings(zona_horaria="Argentina/San_Rafael")
