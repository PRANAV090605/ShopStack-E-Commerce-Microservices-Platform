import uuid
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Payment Service")


class PaymentRequest(BaseModel):
    amount: float


@app.get("/")
def root():
    return {"service": "payment-service", "status": "running"}


@app.post("/pay")
def process_payment(payment: PaymentRequest):
    # Simulated payment processing (swap for Stripe/PayPal integration later)
    transaction_id = str(uuid.uuid4())
    return {
        "status": "success",
        "amount": payment.amount,
        "transaction_id": transaction_id,
    }
