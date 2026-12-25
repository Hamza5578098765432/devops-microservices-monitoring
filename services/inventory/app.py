from contextlib import asynccontextmanager

from fastapi import HTTPException
from pydantic import BaseModel, Field

from common import base_app, connection, wait_for_db

SCHEMA = """-- inventory
CREATE TABLE IF NOT EXISTS stock (product_id INTEGER PRIMARY KEY, quantity INTEGER NOT NULL CHECK(quantity >= 0));"""


@asynccontextmanager
async def lifespan(app):
    wait_for_db(SCHEMA)
    yield


app = base_app("inventory")
app.router.lifespan_context = lifespan


class StockIn(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=0)


@app.get("/stock/{product_id}")
def get_stock(product_id: int):
    with connection() as conn:
        row = conn.execute("SELECT quantity FROM stock WHERE product_id=%s", (product_id,)).fetchone()
    return {"product_id": product_id, "quantity": row[0] if row else 0}


@app.post("/stock", status_code=200)
def set_stock(stock: StockIn):
    with connection() as conn:
        conn.execute("INSERT INTO stock(product_id, quantity) VALUES (%s,%s) ON CONFLICT(product_id) DO UPDATE SET quantity=EXCLUDED.quantity", (stock.product_id, stock.quantity))
    return {"product_id": stock.product_id, "quantity": stock.quantity}


@app.post("/stock/{product_id}/reserve")
def reserve(product_id: int, quantity: int):
    if quantity < 1:
        raise HTTPException(400, "quantity must be positive")
    with connection() as conn:
        row = conn.execute("UPDATE stock SET quantity=quantity-%s WHERE product_id=%s AND quantity >= %s RETURNING quantity", (quantity, product_id, quantity)).fetchone()
    if row is None:
        raise HTTPException(409, "insufficient stock")
    return {"product_id": product_id, "remaining": row[0]}
