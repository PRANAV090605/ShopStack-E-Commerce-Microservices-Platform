from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Catalog Service")


class Product(BaseModel):
    id: int
    name: str
    price: float
    stock: int


# In-memory product catalog (swap for PostgreSQL later)
PRODUCTS = {
    1: Product(id=1, name="Wireless Mouse", price=19.99, stock=50),
    2: Product(id=2, name="Mechanical Keyboard", price=79.99, stock=30),
    3: Product(id=3, name="USB-C Hub", price=24.99, stock=100),
    4: Product(id=4, name="Laptop Stand", price=34.99, stock=25),
}


@app.get("/")
def root():
    return {"service": "catalog-service", "status": "running"}


@app.get("/products")
def list_products():
    return list(PRODUCTS.values())


@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = PRODUCTS.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products/{product_id}/reserve")
def reserve_stock(product_id: int, quantity: int = 1):
    product = PRODUCTS.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.stock < quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    product.stock -= quantity
    return {"product_id": product_id, "remaining_stock": product.stock}
