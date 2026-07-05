from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, List

app = FastAPI(title="Cart Service")


class CartItem(BaseModel):
    product_id: int
    quantity: int


# In-memory cart store: { user_id: [CartItem, ...] }
CARTS: Dict[str, List[CartItem]] = {}


@app.get("/")
def root():
    return {"service": "cart-service", "status": "running"}


@app.get("/cart/{user_id}")
def get_cart(user_id: str):
    return {"user_id": user_id, "items": CARTS.get(user_id, [])}


@app.post("/cart/{user_id}/add")
def add_to_cart(user_id: str, item: CartItem):
    CARTS.setdefault(user_id, [])
    for existing in CARTS[user_id]:
        if existing.product_id == item.product_id:
            existing.quantity += item.quantity
            return {"user_id": user_id, "items": CARTS[user_id]}
    CARTS[user_id].append(item)
    return {"user_id": user_id, "items": CARTS[user_id]}


@app.delete("/cart/{user_id}/clear")
def clear_cart(user_id: str):
    if user_id not in CARTS:
        raise HTTPException(status_code=404, detail="Cart not found")
    CARTS[user_id] = []
    return {"user_id": user_id, "items": []}
