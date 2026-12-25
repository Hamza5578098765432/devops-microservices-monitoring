import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

BASE_URL = os.getenv("BASE_URL", "http://localhost:8003")


@pytest.mark.skipif(os.getenv("RUN_SELENIUM") != "1", reason="set RUN_SELENIUM=1 with Chrome/ChromeDriver installed")
def test_orders_home_and_health():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)
    try:
        for _ in range(30):
            try:
                driver.get(BASE_URL)
                break
            except Exception:
                time.sleep(2)
        assert "Orders service" in driver.title
        assert driver.find_element(By.LINK_TEXT, "API docs").is_displayed()
        driver.get(f"{BASE_URL}/health")
        assert '"status":"ok"' in driver.find_element(By.TAG_NAME, "body").text.replace(" ", "")
    finally:
        driver.quit()
