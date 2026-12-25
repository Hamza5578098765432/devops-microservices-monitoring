from contextlib import asynccontextmanager

from fastapi import HTTPException
from pydantic import BaseModel, Field

from common import base_app, connection, wait_for_db

SCHEMA = """-- catalog
CREATE TABLE IF NOT EXISTS products (id SERIAL PRIMARY KEY, name TEXT NOT NULL, price NUMERIC(10,2) NOT NULL CHECK(price >= 0));"""


@asynccontextmanager
async def lifespan(app):
    wait_for_db(SCHEMA)
    yield


app = base_app("catalog")
app.router.lifespan_context = lifespan


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)


@app.get("/products")
def list_products():
    with connection() as conn:
        rows = conn.execute("SELECT id, name, price FROM products ORDER BY id").fetchall()
    return [{"id": r[0], "name": r[1], "price": float(r[2])} for r in rows]


@app.get("/products/{product_id}")
def get_product(product_id: int):
    with connection() as conn:
        row = conn.execute("SELECT id, name, price FROM products WHERE id=%s", (product_id,)).fetchone()
    if not row:
        raise HTTPException(404, "product not found")
    return {"id": row[0], "name": row[1], "price": float(row[2])}


@app.post("/products", status_code=201)
def add_product(product: ProductIn):
    with connection() as conn:
        row = conn.execute("INSERT INTO products(name, price) VALUES (%s,%s) RETURNING id, name, price", (product.name, product.price)).fetchone()
    return {"id": row[0], "name": row[1], "price": float(row[2])}
