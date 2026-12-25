import os
from contextlib import asynccontextmanager

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field

from common import base_app, connection, wait_for_db

CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:8001")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://localhost:8002")
SCHEMA = """-- orders
CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, product_id INTEGER NOT NULL, quantity INTEGER NOT NULL, unit_price NUMERIC(10,2) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());"""


@asynccontextmanager
async def lifespan(app):
    wait_for_db(SCHEMA)
    yield


app = base_app("orders")
app.router.lifespan_context = lifespan


class OrderIn(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


@app.get("/orders")
def list_orders():
    with connection() as conn:
        rows = conn.execute("SELECT id, product_id, quantity, unit_price, created_at FROM orders ORDER BY id DESC LIMIT 100").fetchall()
    return [{"id": r[0], "product_id": r[1], "quantity": r[2], "unit_price": float(r[3]), "created_at": r[4].isoformat()} for r in rows]


@app.post("/orders", status_code=201)
def create_order(order: OrderIn):
    try:
        with httpx.Client(timeout=3) as client:
            product_resp = client.get(f"{CATALOG_URL}/products/{order.product_id}")
            if product_resp.status_code == 404:
                raise HTTPException(404, "product not found")
            product_resp.raise_for_status()
            product = product_resp.json()
            stock_resp = client.post(f"{INVENTORY_URL}/stock/{order.product_id}/reserve", params={"quantity": order.quantity})
            if stock_resp.status_code == 409:
                raise HTTPException(409, "insufficient stock")
            stock_resp.raise_for_status()
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        raise HTTPException(503, f"dependency unavailable: {exc.__class__.__name__}") from exc
    with connection() as conn:
        row = conn.execute("INSERT INTO orders(product_id, quantity, unit_price) VALUES (%s,%s,%s) RETURNING id, product_id, quantity, unit_price, created_at", (order.product_id, order.quantity, product["price"])).fetchone()
    return {"id": row[0], "product_id": row[1], "quantity": row[2], "unit_price": float(row[3]), "created_at": row[4].isoformat()}
