
import importlib.util
import pathlib
import sys

import pytest

pytest.importorskip(
    "fastapi",
    reason="install requirements-dev.txt to run API unit tests",
)
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services"))


def load_service(name):
    path = ROOT / "services" / name / "app.py"
    spec = importlib.util.spec_from_file_location(f"{name}_app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_rejects_invalid_product_input():
    app = load_service("catalog").app
    client = TestClient(app)

    response = client.post(
        "/products",
        json={"name": "", "price": -2},
    )

    assert response.status_code == 422


def test_inventory_rejects_negative_stock_input():
    app = load_service("inventory").app
    client = TestClient(app)

    response = client.post(
        "/stock",
        json={"product_id": 1, "quantity": -1},
    )

    assert response.status_code == 422


def test_order_rejects_nonpositive_quantity_without_dependencies():
    app = load_service("orders").app
    client = TestClient(app)

    response = client.post(
        "/orders",
        json={"product_id": 1, "quantity": 0},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "name,port",
    [
        ("catalog", 8001),
        ("inventory", 8002),
        ("orders", 8003),
    ],
)
def test_each_service_has_health_and_metrics_routes(name, port):
    module = load_service(name)
    routes = {route.path for route in module.app.routes}

    assert "/health" in routes
    assert "/metrics" in routes
    assert port in (8001, 8002, 8003)
