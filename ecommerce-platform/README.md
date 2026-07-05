# ShopStack — E-Commerce Microservices Platform

A full-stack e-commerce demo built as a microservices architecture: independent FastAPI
backend services, an API Gateway as the single entry point, and a vanilla JS/HTML/CSS
frontend — all containerized and orchestrated with Docker Compose. Kubernetes manifests
are included for a GitOps/cloud-native extension.

> Note on origin: this rebuilds the architecture described in the public
> `Mohamedabass2/ecommerce-microservices` repo. That repo's README documents this exact
> design, but its actual source code (the four service folders) was never committed —
> only the README and a Kubernetes manifest exist there. Everything under
> `catalog-service/`, `cart-service/`, `order-service/`, `payment-service/`,
> `api-gateway/`, and `frontend/` in this project is original working code written to
> match that documented design, so it's safe to present as your own implementation —
> just be ready to explain every part of it (see "Viva / Demo Talking Points" below).

## Architecture

```
                        ┌─────────────┐
                        │  Frontend   │  (nginx, static HTML/CSS/JS)
                        │  :3000      │
                        └──────┬──────┘
                               │ REST (JSON)
                        ┌──────▼──────┐
                        │ API Gateway │  :8000
                        │  (FastAPI)  │
                        └──┬───┬───┬──┘
              ┌────────────┘   │   └────────────┐
              │                │                │
      ┌───────▼──────┐ ┌───────▼──────┐ ┌───────▼──────┐ ┌──────────────┐
      │Catalog Service│ │ Cart Service │ │Order Service │─▶│Payment Service│
      │    :8001      │ │    :8002     │ │    :8003     │ │    :8004      │
      └───────────────┘ └──────────────┘ └───────────────┘ └──────────────┘
```

- **Frontend** — single-page storefront (catalog, cart, checkout, order history). Talks
  only to the API Gateway, never to individual services directly.
- **API Gateway** — single entry point, routes `/api/products`, `/api/cart`,
  `/api/orders`, `/api/pay` to the right backend service. Handles CORS so the frontend
  can be served from a different origin.
- **Catalog Service** — owns product data (name, price, stock). Exposes stock reservation.
- **Cart Service** — owns per-user cart state.
- **Order Service** — orchestrates checkout: validates stock + price via Catalog,
  charges via Payment, then reserves stock. This is the one service that talks to two
  other services — a good place to discuss the orchestration vs. choreography pattern.
- **Payment Service** — simulates a payment gateway and returns a transaction ID.

Each service owns its own data and has no shared database — a core microservices
principle worth calling out explicitly in a viva.

## Tech Stack

| Layer          | Technology                          |
|----------------|--------------------------------------|
| Backend        | Python, FastAPI, Uvicorn, httpx      |
| Frontend       | HTML, CSS, vanilla JavaScript        |
| Containers     | Docker, Docker Compose               |
| Orchestration  | Kubernetes manifests (`k8s/`) — optional stretch goal |
| API style      | REST / JSON                          |

## Project Structure

```
ecommerce-platform/
├── catalog-service/
│   ├── app/main.py
│   ├── Dockerfile
│   └── requirements.txt
├── cart-service/
│   ├── app/main.py
│   ├── Dockerfile
│   └── requirements.txt
├── order-service/
│   ├── app/main.py
│   ├── Dockerfile
│   └── requirements.txt
├── payment-service/
│   ├── app/main.py
│   ├── Dockerfile
│   └── requirements.txt
├── api-gateway/
│   ├── app/main.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── config.js
│   └── Dockerfile
├── k8s/
│   └── ecommerce.yaml
├── docker-compose.yml
└── README.md
```

## Prerequisites

- Docker Desktop (or Docker Engine + Compose plugin) installed and running.
- Nothing else — Python dependencies are installed inside the containers.

## How to Run

1. **Unzip and enter the project folder**
   ```bash
   unzip ecommerce-platform.zip
   cd ecommerce-platform
   ```

2. **Build and start everything**
   ```bash
   docker compose up --build
   ```
   First run takes a couple of minutes (pulling base images, installing dependencies).
   Subsequent runs are much faster.

3. **Open the storefront**
   ```
   http://localhost:3000
   ```
   Browse products → add to cart → check the Cart tab → Checkout & Pay → see it land
   in Order History.

4. **Stop everything**
   ```bash
   docker compose down
   ```
   (Press `Ctrl+C` first if running in the foreground.)

### Ports Reference

| Service         | URL                          |
|------------------|-------------------------------|
| Frontend         | http://localhost:3000        |
| API Gateway      | http://localhost:8000/api    |
| Catalog Service  | http://localhost:8001        |
| Cart Service     | http://localhost:8002        |
| Order Service    | http://localhost:8003        |
| Payment Service  | http://localhost:8004        |

Each FastAPI service also auto-generates interactive API docs at `/docs`, e.g.
http://localhost:8001/docs — genuinely useful to show live during a demo.

## Testing Individual Services with curl

```bash
# List products
curl http://localhost:8000/api/products

# Add an item to a cart
curl -X POST http://localhost:8000/api/cart/u-101/add \
  -H "Content-Type: application/json" \
  -d '{"product_id": 1, "quantity": 2}'

# View cart
curl http://localhost:8000/api/cart/u-101

# Place an order (validates stock, charges payment, reserves stock)
curl -X POST http://localhost:8000/api/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id": "u-101", "items": [{"product_id": 1, "quantity": 1}]}'
```

## Optional: Kubernetes Deployment

The `k8s/ecommerce.yaml` manifest (from the original repo) defines Deployments and
ClusterIP Services for each backend service. To extend this into the full GitOps setup
the original README describes:

1. Build each service's image locally (`docker build -t catalog-service ./catalog-service`, etc.)
2. Create a local cluster with KinD: `kind create cluster`
3. Load images into the cluster: `kind load docker-image catalog-service`
4. Apply the manifest: `kubectl apply -f k8s/ecommerce.yaml`
5. (Stretch) Install ArgoCD and point it at your GitHub repo for continuous deployment.

This is a good "Future Work" slide item if you don't have time to fully implement it.

## Suggested Enhancements (good for the report's "Future Scope" section)

- **Persistent storage**: swap in-memory dicts for PostgreSQL per service (Order and
  Cart services are the best candidates to start with).
- **Authentication**: JWT-based auth at the gateway, so `user_id` comes from a verified
  token instead of being passed in plain.
- **Async messaging**: replace the Order Service's synchronous calls to Payment/Catalog
  with RabbitMQ/Kafka events for better resilience.
- **Observability**: add Prometheus + Grafana, or simple structured logging with
  correlation IDs across services.
- **Tests**: pytest + httpx for each service's endpoints.

## Viva / Demo Talking Points

- Why microservices over a monolith here: independent scaling (Catalog reads are far
  more frequent than Payment writes), independent deployability, fault isolation.
- Why an API Gateway: single origin for the frontend (avoids CORS complexity), a place
  to add cross-cutting concerns later (auth, rate limiting, logging) without touching
  every service.
- Why Order Service does orchestration rather than the frontend calling each service
  directly: keeps business logic (validate → charge → reserve) in one place, atomic
  from the client's point of view.
- Trade-off to acknowledge: no distributed transaction/rollback yet — if stock
  reservation fails after payment succeeds, there's no compensating transaction. This is
  intentionally flagged as a "Future Enhancement" (saga pattern) rather than hidden.
