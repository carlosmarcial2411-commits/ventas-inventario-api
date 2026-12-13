def test_resumen_sin_ventas(client):
    r = client.get("/reportes/resumen")
    assert r.json() == {"cantidad_ventas": 0, "total_facturado": "0.00", "ticket_promedio": "0.00"}


def test_resumen_y_mas_vendidos(client, producto):
    a = producto(sku="PROD-A", nombre="Acondicionador", precio="100", stock=50)
    b = producto(sku="PROD-B", nombre="Botox capilar", precio="300", stock=50)

    client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 5}]})
    client.post("/ventas", json={"items": [{"producto_id": b["id"], "cantidad": 1}]})

    resumen = client.get("/reportes/resumen").json()
    assert resumen == {
        "cantidad_ventas": 2,
        "total_facturado": "800.00",
        "ticket_promedio": "400.00",
    }

    ranking = client.get("/reportes/productos-mas-vendidos").json()
    assert ranking[0]["nombre"] == "Acondicionador"
    assert ranking[0]["unidades_vendidas"] == 5

    por_dia = client.get("/reportes/ventas-por-dia").json()
    assert len(por_dia) == 1
    assert por_dia[0]["cantidad_ventas"] == 2
