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


def test_reportes_no_cuentan_ventas_anuladas(client, producto):
    a = producto(precio="100", stock=50)
    client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 1}]})
    anulada = client.post("/ventas", json={"items": [{"producto_id": a["id"], "cantidad": 9}]})
    client.delete(f"/ventas/{anulada.json()['id']}")

    assert client.get("/reportes/resumen").json() == {
        "cantidad_ventas": 1,
        "total_facturado": "100.00",
        "ticket_promedio": "100.00",
    }
    assert client.get("/reportes/productos-mas-vendidos").json()[0]["unidades_vendidas"] == 1
    assert client.get("/reportes/ventas-por-dia").json()[0]["cantidad_ventas"] == 1


def test_hasta_incluye_el_ultimo_dia(client, vender_el):
    vender_el("2026-03-09T23:59:59-03:00")
    vender_el("2026-03-10T00:00:00-03:00")
    vender_el("2026-03-10T23:59:59-03:00")
    vender_el("2026-03-11T00:00:00-03:00")
    r = client.get("/reportes/resumen", params={"desde": "2026-03-10", "hasta": "2026-03-10"})
    assert r.json()["cantidad_ventas"] == 2


def test_filtro_con_hora_respeta_el_instante(client, vender_el):
    vender_el("2026-03-10T10:00:00-03:00")
    vender_el("2026-03-10T18:00:00-03:00")
    for hasta in ("2026-03-10T12:00:00", "2026-03-10T15:00:00Z", "2026-03-10T12:00:00-03:00"):
        r = client.get("/reportes/resumen", params={"hasta": hasta})
        assert r.json()["cantidad_ventas"] == 1, hasta
    r = client.get("/reportes/resumen", params={"hasta": "2026-03-10T00:00:00"})
    assert r.json()["cantidad_ventas"] == 0


def test_fecha_invalida(client):
    assert client.get("/reportes/resumen", params={"hasta": "2026-13-45"}).status_code == 422
    assert client.get("/reportes/resumen", params={"hasta": "ayer"}).status_code == 422


def test_ventas_por_dia_agrupa_en_hora_local(client, vender_el):
    # Las 22:30 en Argentina ya son el día siguiente en UTC.
    vender_el("2026-03-10T09:00:00-03:00")
    vender_el("2026-03-10T22:30:00-03:00")
    dias = client.get("/reportes/ventas-por-dia").json()
    assert [(d["dia"], d["cantidad_ventas"]) for d in dias] == [("2026-03-10", 2)]
