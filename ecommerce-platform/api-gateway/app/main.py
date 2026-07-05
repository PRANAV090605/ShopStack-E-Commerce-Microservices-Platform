import os
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog-service:80")
CART_URL = os.getenv("CART_URL", "http://cart-service:80")
ORDER_URL = os.getenv("ORDER_URL", "http://order-service:80")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://payment-service:80")

ROUTES = {
    "products": CATALOG_URL,
    "cart": CART_URL,
    "orders": ORDER_URL,
    "pay": PAYMENT_URL,
}


@app.get("/")
def root():
    return {"service": "api-gateway", "status": "running", "routes": list(ROUTES.keys())}


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def gateway(path: str, request: Request):
    # First path segment decides which microservice handles the request
    segment = path.split("/")[0]
    target_base = ROUTES.get(segment)

    if not target_base:
        return Response(content='{"detail":"Unknown route"}', status_code=404, media_type="application/json")

    target_url = f"{target_base}/{path}"
    body = await request.body()

    async with httpx.AsyncClient() as client:
        resp = await client.request(
            method=request.method,
            url=target_url,
            params=dict(request.query_params),
            content=body,
            headers={"content-type": request.headers.get("content-type", "application/json")},
            timeout=15.0,
        )

    return Response(content=resp.content, status_code=resp.status_code, media_type="application/json")
