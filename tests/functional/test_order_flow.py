import json
import os
import urllib.error
import urllib.request

import pytest

BASE_URL = os.getenv("BASE_URL", "http://localhost:8003")
CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:8001")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://localhost:8002")


def call(url, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


@pytest.mark.skipif(os.getenv("RUN_INTEGRATION") != "1", reason="set RUN_INTEGRATION=1 with Compose stack running")
def test_order_flow_checks_catalog_and_reserves_inventory():
    _, product = call(f"{CATALOG_URL}/products", "POST", {"name": "Functional test item", "price": 4.25})
    call(f"{INVENTORY_URL}/stock", "POST", {"product_id": product["id"], "quantity": 3})
    status, order = call(f"{BASE_URL}/orders", "POST", {"product_id": product["id"], "quantity": 2})
    assert status == 201
    assert order["product_id"] == product["id"]
    assert order["quantity"] == 2
    assert order["unit_price"] == 4.25
    _, remaining = call(f"{INVENTORY_URL}/stock/{product['id']}")
    assert remaining["quantity"] == 1

    status, _ = call(f"{BASE_URL}/orders", "POST", {"product_id": product["id"], "quantity": 2})
    assert status == 409
