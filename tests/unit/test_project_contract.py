import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_three_independent_services_have_http_apps_and_dockerfiles():
    for service in ("catalog", "inventory", "orders"):
        source = ROOT / "services" / service / "app.py"
        tree = ast.parse(source.read_text())
        assert any(isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "app" for t in node.targets) for node in tree.body)
        assert (ROOT / "services" / service / "Dockerfile").is_file()


def test_dependency_chain_and_persistent_monitoring_config_are_present():
    orders = (ROOT / "services/orders/app.py").read_text()
    assert "CATALOG_URL" in orders and "INVENTORY_URL" in orders
    assert "PersistentVolumeClaim" in (ROOT / "k8s/database.yaml").read_text()
    assert "HorizontalPodAutoscaler" in (ROOT / "k8s/apps.yaml").read_text()
    assert (ROOT / "monitoring/prometheus.yml").is_file()
    assert (ROOT / "monitoring/grafana-dashboard.json").is_file()


def test_jenkins_pipeline_has_required_delivery_stages():
    pipeline = (ROOT / "Jenkinsfile").read_text()
    for stage in ("Checkout", "Build and Unit Test", "Functional Test", "Docker Image Creation", "DockerHub Push", "Kubernetes Deployment", "Kubernetes Cleanup"):
        assert f"stage('{stage}')" in pipeline
