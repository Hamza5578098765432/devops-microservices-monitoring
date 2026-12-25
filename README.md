# COMSATS DevOps microservices demo

A small CI/CD and monitoring project with three FastAPI services: **catalog** (products), **inventory** (stock), and **orders** (creates an order after checking the other two services). PostgreSQL stores catalog, inventory, and orders data on a persistent volume. Prometheus scrapes each service; Grafana is provisioned with a Prometheus data source.

## Architecture

`client -> orders -> catalog + inventory -> PostgreSQL`

Catalog and inventory own their respective data. Orders uses service DNS names in Compose and Kubernetes. All services expose `/health` and `/metrics`. The simple `/` pages are usable for browser smoke tests; `/docs` provides interactive API documentation.

## Run locally (Docker required)

```sh
cp .env.example .env
docker compose up --build -d
docker compose ps
curl http://localhost:8003/health
curl http://localhost:8003/orders
```

Endpoints: catalog `http://localhost:8001`, inventory `http://localhost:8002`, orders `http://localhost:8003`; Prometheus `http://localhost:9090`; Grafana `http://localhost:3000` (`admin` / `admin` on first run; change for anything beyond a local demo). Seed products and inventory are inserted on first database initialization.

Create an order:

```sh
curl -X POST http://localhost:8003/orders \
  -H 'Content-Type: application/json' \
  -d '{"product_id":1,"quantity":1}'
```

## Tests

```sh
python3 -m pip install -r requirements-dev.txt
pytest -q
```

Unit tests run without PostgreSQL. Compose integration checks and browser checks need the stack running. Run the interservice order and inventory test with `RUN_INTEGRATION=1 pytest -q tests/functional/test_order_flow.py`. Selenium uses `BASE_URL` (default `http://localhost:8003`) and Chrome/Chromium with a matching driver; run with `RUN_SELENIUM=1 pytest -q tests/functional/test_browser.py`. It checks the rendered order page and health endpoint. Do not interpret an unrun browser test as passing.

## Jenkins

Configure a multibranch or pipeline job from this repository. For image publishing, add a Jenkins credential with ID `dockerhub-creds` (username/password) and set `DOCKERHUB_USER` as a job environment variable. No credentials are included here. The pipeline runs unit tests, starts the app for functional checks, builds and pushes images, deploys Kubernetes manifests, waits for rollout, and has a cleanup stage. Set `PUBLISH_IMAGES=true` only after configuring DockerHub access. Jenkins needs Docker, kubectl, Minikube, Python, and Chrome/ChromeDriver available on its agent. Set `KUBE_CONTEXT` if needed.

## Kubernetes / Minikube

```sh
minikube start
kubectl apply -f k8s/
kubectl get pods,svc,pvc,hpa
kubectl port-forward svc/orders 8003:8003
```

Replace `DOCKERHUB_USER` in `k8s/apps.yaml` (or use Jenkins substitution) before deploying images outside a local build. For local Minikube images, build with `eval "$(minikube docker-env)"`, then from the repository root run `docker build -f services/catalog/Dockerfile -t devops-demo/catalog:latest .` (repeat for inventory and orders); manifests default to `IfNotPresent`. The database PVC uses the cluster's default storage class. Metrics Server is required for HPA: `minikube addons enable metrics-server`. To demonstrate scaling, run `python3 scripts/load_test.py --url http://localhost:8003/health --seconds 60` while port-forwarding. CPU requests/limits and HPA are defined for all three services.

Prometheus and Grafana run in the cluster from `k8s/monitoring.yaml`. Port-forward Prometheus `kubectl port-forward svc/prometheus 9090:9090` and Grafana `kubectl port-forward svc/grafana 3000:3000`. The dashboard can be imported/provisioned using the supplied `monitoring/grafana-dashboard.json`.

## Resilience and rolling updates

Deployments use readiness/liveness probes, multiple replicas for stateless services, and rolling update settings. PostgreSQL is a single replica backed by the PVC. Demonstrate recovery by deleting an app pod (`kubectl delete pod ...`) and observing its Deployment recreate it. Change an image tag and reapply to observe rolling replacement. Orders returns a clear 503 when a dependency is unavailable; it does not silently create a partial order.

## Cleanup

```sh
docker compose down                 # preserve database volume
docker compose down -v              # delete local database volume
kubectl delete -f k8s/              # deletes app resources and PVC (PV is retained)
```

This repository intentionally does not push to GitHub/DockerHub or deploy to a remote cluster.
