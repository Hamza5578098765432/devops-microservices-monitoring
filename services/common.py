import os
import time
from contextlib import contextmanager

import psycopg
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://devops:devops_local_only@localhost:5432/devops_demo")
REQUESTS = Counter("http_requests_total", "HTTP requests", ["service"])


@contextmanager
def connection():
    with psycopg.connect(DATABASE_URL) as conn:
        yield conn


def base_app(name: str) -> FastAPI:
    app = FastAPI(title=f"{name.title()} service", version="1.0.0")

    @app.middleware("http")
    async def count_requests(request, call_next):
        response = await call_next(request)
        REQUESTS.labels(name).inc()
        return response

    @app.get("/health")
    def health():
        try:
            with connection() as conn:
                conn.execute("SELECT 1")
            return {"status": "ok", "service": name, "database": "ok"}
        except Exception as exc:
            return Response(content=f"database unavailable: {exc}", status_code=503)

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/", response_class=HTMLResponse)
    def home():
        return f"<html><title>{name.title()} service</title><h1>{name.title()} service</h1><p><a href='/docs'>API docs</a> · <a href='/health'>Health</a></p></html>"

    return app


def wait_for_db(init_sql: str):
    for attempt in range(30):
        try:
            with connection() as conn:
                conn.execute(init_sql)
                if "catalog" in init_sql:
                    conn.execute("INSERT INTO products(name, price) VALUES ('Demo Widget', 9.99) ON CONFLICT (id) DO NOTHING")
                if "inventory" in init_sql:
                    conn.execute("INSERT INTO stock(product_id, quantity) VALUES (1, 100) ON CONFLICT (product_id) DO NOTHING")
            return
        except Exception:
            if attempt == 29:
                raise
            time.sleep(2)
