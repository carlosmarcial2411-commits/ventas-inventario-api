# API de Ventas e Inventario

API REST para que un comercio gestione su catálogo, su stock, sus clientes y sus ventas, con reportes de facturación. Está construida con **FastAPI**, **SQLAlchemy 2** y **PostgreSQL**, empaquetada con **Docker** y con tests automatizados que corren en **GitHub Actions**.

La idea surge de mi trabajo en un comercio de insumos profesionales, donde el control de stock y el seguimiento de ventas se hacían a mano.

![CI](https://github.com/carlosmarcial2411-commits/ventas-inventario-api/actions/workflows/ci.yml/badge.svg)

**Demo en vivo:** [ventas-inventario-api.onrender.com/docs](https://ventas-inventario-api.onrender.com/docs) (documentación interactiva para probar cada endpoint). Está en el plan gratuito de Render, así que la primera carga puede tardar alrededor de un minuto si estuvo inactiva.

## Funcionalidades

- **Productos y categorías:** alta, edición, búsqueda por nombre o SKU, paginación y baja lógica (el historial de ventas se conserva).
- **Control de stock:** ingresos y egresos manuales que nunca dejan el stock en negativo, y alerta de productos con stock bajo.
- **Clientes:** registro de clientes e historial de compras de cada uno.
- **Ventas transaccionales:** cada venta valida el stock, lo descuenta y calcula los totales en una sola transacción. Si un producto no alcanza, no se guarda nada. Las filas se bloquean con `SELECT ... FOR UPDATE` para que dos ventas simultáneas no vendan el mismo stock.
- **Anulación de ventas:** al anular una venta, el stock se repone y la venta queda registrada como anulada, con su fecha. No cuenta en los reportes y no se puede anular dos veces.
- **Reportes:** resumen de facturación y ticket promedio, ranking de productos más vendidos y ventas por día, con filtro por fechas. Los días se cuentan en la hora local del comercio (`ZONA_HORARIA`), aunque la base guarda todo en UTC.

## Tecnologías

| Área | Herramientas |
| --- | --- |
| Lenguaje y framework | Python 3.12, FastAPI, Pydantic v2 |
| Base de datos | PostgreSQL 16, SQLAlchemy 2 (ORM) |
| Tests y calidad | pytest, Ruff |
| Infraestructura | Docker, Docker Compose, GitHub Actions |

## Cómo correrlo

### Opción 1: con Docker (recomendada)

```bash
docker compose up --build
```

La API queda en `http://localhost:8000` y la documentación interactiva en `http://localhost:8000/docs`.

Para cargar datos de ejemplo (productos, clientes y dos semanas de ventas):

```bash
docker compose exec api python -m scripts.cargar_datos_ejemplo
```

### Opción 2: local, con Python

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements-dev.txt
copy .env.example .env        # y ajustá DATABASE_URL a tu PostgreSQL
uvicorn app.main:app --reload
```

## Tests

```bash
pytest
```

Por defecto los tests usan SQLite en memoria, así que no hace falta tener una base levantada. Para correrlos contra PostgreSQL:

```bash
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ventas pytest
```

En GitHub Actions se ejecutan las dos variantes, más el linter, en cada push.

## Endpoints principales

| Método | Ruta | Descripción |
| --- | --- | --- |
| `POST` | `/productos` | Crear producto |
| `GET` | `/productos?buscar=&categoria_id=` | Listar y buscar productos |
| `POST` | `/productos/{id}/stock` | Ingreso o egreso de stock |
| `GET` | `/productos/stock-bajo?umbral=5` | Productos para reponer |
| `POST` | `/clientes` | Crear cliente |
| `GET` | `/clientes/{id}/ventas` | Historial de compras |
| `POST` | `/ventas` | Registrar venta |
| `GET` | `/ventas?fecha_desde=&fecha_hasta=&incluir_anuladas=` | Listar ventas |
| `DELETE` | `/ventas/{id}` | Anular venta y reponer stock |
| `GET` | `/reportes/resumen` | Facturación y ticket promedio |
| `GET` | `/reportes/productos-mas-vendidos` | Ranking de productos |
| `GET` | `/reportes/ventas-por-dia` | Ventas agrupadas por día |

En los filtros de fecha, un día sin hora (`2026-12-15`) se toma completo. También se puede mandar un momento exacto (`2026-12-15T18:00:00`).

Ejemplo de venta:

```json
POST /ventas
{
  "cliente_id": 1,
  "items": [
    { "producto_id": 1, "cantidad": 2 },
    { "producto_id": 4, "cantidad": 1 }
  ]
}
```

## Estructura

```
app/
├── core/config.py       # Configuración por variables de entorno
├── db.py                # Conexión y sesión de base de datos
├── fechas.py            # Filtros por fecha en la hora local del comercio
├── models.py            # Modelos SQLAlchemy
├── schemas.py           # Validación de entrada y salida (Pydantic)
├── services/ventas.py   # Lógica de negocio de ventas (transacciones y stock)
└── routers/             # Endpoints por recurso
tests/                   # Tests de integración con pytest
scripts/                 # Carga de datos de ejemplo
```

## Próximos pasos

- Autenticación con JWT y roles (administrador / vendedor).
- Migraciones de base de datos con Alembic.
- Historial de movimientos de stock.
- Exportación de reportes a CSV.

## Autor

**Carlos Valentin Reta Marcial**, estudiante de Ingeniería en Sistemas de Información (UTN FRSR).
[LinkedIn](https://www.linkedin.com/in/carlos-valentin-reta-marcial-a3604b28a/)
