import pytest


def test_crear_y_obtener_producto(client, producto):
    creado = producto()
    r = client.get(f"/productos/{creado['id']}")
    assert r.status_code == 200
    assert r.json()["sku"] == "PROD-1"
    assert r.json()["stock"] == 10


def test_sku_duplicado_devuelve_409(client, producto):
    producto()
    r = client.post("/productos", json={"sku": "PROD-1", "nombre": "Otro", "precio": "10"})
    assert r.status_code == 409


def test_precio_negativo_es_invalido(client):
    r = client.post("/productos", json={"sku": "X-1", "nombre": "Malo", "precio": "-5"})
    assert r.status_code == 422


def test_buscar_por_nombre_o_sku(client, producto):
    producto(sku="TINTE-01", nombre="Tinte rubio")
    producto(sku="SHAMP-01", nombre="Shampoo neutro")
    r = client.get("/productos", params={"buscar": "tinte"})
    assert [p["sku"] for p in r.json()] == ["TINTE-01"]


def test_ajuste_de_stock(client, producto):
    p = producto(stock=3)
    r = client.post(f"/productos/{p['id']}/stock", json={"cantidad": 7, "motivo": "Ingreso"})
    assert r.json()["stock"] == 10

    r = client.post(f"/productos/{p['id']}/stock", json={"cantidad": -11, "motivo": "Rotura"})
    assert r.status_code == 409
    assert client.get(f"/productos/{p['id']}").json()["stock"] == 10


def test_stock_bajo(client, producto):
    producto(sku="PROD-A", stock=2)
    producto(sku="PROD-B", stock=50)
    r = client.get("/productos/stock-bajo", params={"umbral": 5})
    assert [p["sku"] for p in r.json()] == ["PROD-A"]


def test_baja_logica(client, producto):
    p = producto()
    assert client.delete(f"/productos/{p['id']}").status_code == 204
    assert client.get("/productos").json() == []
    assert client.get(f"/productos/{p['id']}").json()["activo"] is False


def test_categoria_inexistente(client):
    r = client.post(
        "/productos", json={"sku": "C-1", "nombre": "Con cat", "precio": "1", "categoria_id": 99}
    )
    assert r.status_code == 404


@pytest.mark.parametrize("campo", ["nombre", "precio", "activo"])
def test_patch_con_null_en_campo_obligatorio_es_invalido(client, producto, campo):
    p = producto()
    r = client.patch(f"/productos/{p['id']}", json={campo: None})
    assert r.status_code == 422
    assert client.get(f"/productos/{p['id']}").json() == p


def test_patch_permite_borrar_campos_opcionales(client, producto):
    p = producto()
    client.patch(f"/productos/{p['id']}", json={"descripcion": "Uso diario"})
    r = client.patch(f"/productos/{p['id']}", json={"descripcion": None, "categoria_id": None})
    assert r.status_code == 200
    assert r.json()["descripcion"] is None


def test_patch_solo_cambia_los_campos_enviados(client, producto):
    p = producto()
    r = client.patch(f"/productos/{p['id']}", json={"precio": "1800.00"})
    assert r.json() == {**p, "precio": "1800.00"}
