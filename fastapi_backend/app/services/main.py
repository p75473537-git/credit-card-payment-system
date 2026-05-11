from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
import httpx
import jwt
import random
import asyncio
import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Payment Processing Service", version="1.0.0")
security = HTTPBearer()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT settings (should match Django)
JWT_SECRET = "your-secret-key-change-in-production"
ALGORITHM = "HS256"

# Django API URL
DJANGO_API_URL = "http://localhost:8000/api"

# Simulated database for payment status
payment_statuses: Dict[str, Dict[str, Any]] = {}


class PaymentRequest(BaseModel):
    card_token: str = Field(..., description="Tokenized card identifier")
    amount: float = Field(..., gt=0, description="Payment amount")
    currency: str = Field("USD", description="Currency code")
    description: Optional[str] = Field(None, description="Payment description")
    metadata: Optional[Dict] = Field(None, description="Additional metadata")


class PaymentResponse(BaseModel):
    transaction_id: str
    status: str
    amount: float
    currency: str
    timestamp: str
    message: str


class PaymentStatusResponse(BaseModel):
    transaction_id: str
    status: str
    amount: float
    timestamp: str
    error_message: Optional[str] = None


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token and extract user_id"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        user_id = payload.get('user_id')
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        return user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")


async def call_django_api(endpoint: str, data: dict, user_id: int):
    """Call Django API to update transaction status"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{DJANGO_API_URL}/{endpoint}/",
                json=data,
                headers={"X-User-Id": str(user_id)}
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to call Django API: {e}")
            return None


@app.post("/api/payments/process/", response_model=PaymentResponse)
async def process_payment(
        payment: PaymentRequest,
        background_tasks: BackgroundTasks,
        user_id: int = Depends(verify_token)
):
    """Process a payment with simulated success/failure"""

    # Validate amount
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

    # Generate unique transaction ID
    transaction_id = f"TXN_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8].upper()}"

    # Simulate payment processing delay
    await asyncio.sleep(1)

    # Simulate payment success/failure (80% success rate)
    # You can modify this based on amount or other criteria
    is_successful = random.random() < 0.8

    # Additional logic: fail payments above $1000 for testing
    if payment.amount > 10000:
        is_successful = False

    status_value = "SUCCESS" if is_successful else "FAILED"
    message = "Payment processed successfully" if is_successful else "Payment failed due to insufficient funds"

    # Store payment status
    payment_statuses[transaction_id] = {
        "status": status_value,
        "amount": payment.amount,
        "currency": payment.currency,
        "user_id": user_id,
        "timestamp": datetime.now().isoformat(),
        "message": message
    }

    # Update transaction in Django (background task)
    background_tasks.add_task(
        call_django_api,
        "transactions/update-status",
        {
            "transaction_id": transaction_id,
            "status": status_value,
            "amount": payment.amount,
            "currency": payment.currency,
            "description": payment.description
        },
        user_id
    )

    logger.info(f"Payment processed: {transaction_id} - {status_value} for user {user_id}")

    return PaymentResponse(
        transaction_id=transaction_id,
        status=status_value,
        amount=payment.amount,
        currency=payment.currency,
        timestamp=datetime.now().isoformat(),
        message=message
    )


@app.get("/api/payments/status/{transaction_id}", response_model=PaymentStatusResponse)
async def get_payment_status(
        transaction_id: str,
        user_id: int = Depends(verify_token)
):
    """Get payment status by transaction ID"""
    if transaction_id not in payment_statuses:
        raise HTTPException(status_code=404, detail="Transaction not found")

    payment_info = payment_statuses[transaction_id]

    # Verify user owns this transaction
    if payment_info["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return PaymentStatusResponse(
        transaction_id=transaction_id,
        status=payment_info["status"],
        amount=payment_info["amount"],
        timestamp=payment_info["timestamp"],
        error_message=None if payment_info["status"] == "SUCCESS" else "Payment failed"
    )


@app.get("/api/payments/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "payment-processor", "timestamp": datetime.now().isoformat()}


@app.get("/")
async def root():
    return {
        "service": "Payment Processing Service",
        "version": "1.0.0",
        "endpoints": [
            "POST /api/payments/process/ - Process a payment",
            "GET /api/payments/status/{transaction_id} - Get payment status",
            "GET /api/payments/health - Health check"
        ]
    }