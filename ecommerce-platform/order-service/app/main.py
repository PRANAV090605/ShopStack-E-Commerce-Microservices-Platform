import os
import itertools
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict
import httpx

app = FastAPI(title="Order Service")

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog-service:80")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://payment-service:80")

_order_id_counter = itertools.count(1)


class OrderItem(BaseModel):
    product_id: int
    quantity: int


class OrderRequest(BaseModel):
    user_id: str
    items: List[OrderItem]


ORDERS: Dict[int, dict] = {}


@app.get("/")
def root():
    return {"service": "order-service", "status": "running"}


@app.post("/orders")
async def create_order(order: OrderRequest):
    total = 0.0
    async with httpx.AsyncClient() as client:
        # Validate stock and calculate total via catalog-service
        for item in order.items:
            resp = await client.get(f"{CATALOG_URL}/products/{item.product_id}")
            if resp.status_code != 200:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
            product = resp.json()
            total += product["price"] * item.quantity

        # Process payment via payment-service
        pay_resp = await client.post(f"{PAYMENT_URL}/pay", json={"amount": total})
        if pay_resp.status_code != 200:
            raise HTTPException(status_code=402, detail="Payment failed")
        payment_result = pay_resp.json()

        # Reserve stock for each item
        for item in order.items:
            await client.post(
                f"{CATALOG_URL}/products/{item.product_id}/reserve",
                params={"quantity": item.quantity},
            )

    order_id = next(_order_id_counter)
    ORDERS[order_id] = {
        "order_id": order_id,
        "user_id": order.user_id,
        "items": [item.dict() for item in order.items],
        "total": round(total, 2),
        "payment_status": payment_result["status"],
        "transaction_id": payment_result["transaction_id"],
    }
    return ORDERS[order_id]


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    order = ORDERS.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.get("/orders")
def list_orders():
    return list(ORDERS.values())
