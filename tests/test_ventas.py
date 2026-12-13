def test_venta_descuenta_stock_y_calcula_total(client, producto):
    a = producto(sku="PROD-A", precio="100.00", stock=10)
    b = producto(sku="PROD-B", precio="250.50", stock=5)

    r = client.post(
        "/ventas",
        json={
            "items": [
                {"producto_id": a["id"], "cantidad": 3},
                {"producto_id": b["id"], "cantidad": 2},
            ]
        },
    )
    assert r.status_code == 201, r.text
    venta = r.json()
    assert venta["total"] == "801.00"
    assert client.get(f"/productos/{a['id']}").json()["stock"] == 7
    assert client.get(f"/productos/{b['id']}").json()["stock"] == 3


def test_items_repetidos_se_agrupan(client, producto):
    a = producto(precio="10", stock=5)
    r = client.post(
        "/ventas",
        json={
            "items": [
                {"producto_id": a["id"], "cantidad": 2},
                {"producto_id": a["id"], "cantidad": 3},
            ]
        },
    )
    assert r.status_code == 201
    assert r.json()["items"][0]["cantidad"] == 5
    assert client.get(f"/productos/{a['id']}").json()["stock"] == 0


def test_stock_insuficiente_no_guarda_nada(client, producto):
    a = producto(sku="PROD-A", stock=10)
    b = producto(sku="PROD-B", stock=1)
    r = client.post(
        "/ventas",
        json={
            "items": [
                {"producto_id": a["id"], "cantidad": 2},
                {"producto_id": b["id"], "cantidad": 5},
            ]
        },
    )
    assert r.status_code == 409
    assert "Stock insuficiente" in r.json()["detail"]
    # Ningún stock cambió y no se registró la venta
    assert client.get(f"/productos/{a['id']}").json()["stock"] == 10
    assert client.get("/ventas").json() == []


def test_producto_inexistente(client):
    r = client.post("/ventas", json={"items": [{"producto_id": 123, "cantidad": 1}]})
    assert r.status_code == 404


def test_venta_sin_items_es_invalida(client):
    assert client.post("/ventas", json={"items": []}).status_code == 422


def test_venta_con_cliente_e_historial(client, producto):
    a = producto(stock=5)
    cliente = client.post("/clientes", json={"nombre": "Ana Pérez", "email": "ana@mail.com"}).json()
    client.post(
        "/ventas",
        json={"cliente_id": cliente["id"], "items": [{"producto_id": a["id"], "cantidad": 1}]},
    )
    historial = client.get(f"/clientes/{cliente['id']}/ventas").json()
    assert len(historial) == 1


def test_anular_venta_repone_stock(client, producto):
    a = producto(stock=5)
    venta = client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 4}]}).json()
    assert client.delete(f"/ventas/{venta['id']}").status_code == 204
    assert client.get(f"/productos/{a['id']}").json()["stock"] == 5


def test_producto_inactivo_no_se_vende(client, producto):
    a = producto(stock=5)
    client.delete(f"/productos/{a['id']}")
    r = client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 1}]})
    assert r.status_code == 409
