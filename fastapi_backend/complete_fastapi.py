#!/usr/bin/env python
"""
COMPLETE FASTAPI PAYMENT PROCESSING MICROSERVICE
Single file containing all FastAPI code for payment processing
"""

from fastapi import FastAPI, HTTPException, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
import uuid
import random
import datetime
import time
import asyncio
from enum import Enum
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Credit Card Payment Processing Microservice",
    description="""
    ## Payment Processing Service

    This microservice handles credit card payment processing with simulated bank integration.

    ### Security Features:
    - No CVV or card numbers are stored
    - All transactions are logged with unique IDs
    - Rate limiting per IP address
    - Input validation on all endpoints

    ### Payment Flow:
    1. Receive payment request with CVV (for validation only)
    2. Validate card details format
    3. Simulate bank processing (random success/failure)
    4. Return transaction result

    ### Success Rate:
    - 80% success rate for demonstration
    - Random failure reasons for realistic simulation
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Payment System Support",
        "email": "support@paymentsystem.com",
    },
    license_info={
        "name": "MIT",
    }
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============= MODELS =============

class PaymentStatus(str, Enum):
    """Payment status enumeration"""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PENDING = "PENDING"


class PaymentRequest(BaseModel):
    """Payment request model"""
    transaction_id: str = Field(..., description="Unique transaction identifier from Django", min_length=8,
                                max_length=100)
    card_last4: str = Field(..., description="Last 4 digits of the card", min_length=4, max_length=4)
    amount: float = Field(..., description="Payment amount in USD", gt=0, le=100000)
    cvv: str = Field(..., description="CVV for validation (never stored)", min_length=3, max_length=4)

    @validator('card_last4')
    def validate_last4(cls, v):
        if not v.isdigit():
            raise ValueError('Card last4 must contain only digits')
        return v

    @validator('cvv')
    def validate_cvv(cls, v):
        if not v.isdigit():
            raise ValueError('CVV must contain only digits')
        return v

    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        if v > 100000:
            raise ValueError('Amount exceeds maximum limit')
        return v

    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "123e4567-e89b-12d3-a456-426614174000",
                "card_last4": "1234",
                "amount": 99.99,
                "cvv": "123"
            }
        }


class PaymentResponse(BaseModel):
    """Payment response model"""
    transaction_id: str = Field(..., description="Unique transaction identifier")
    status: PaymentStatus = Field(..., description="Final payment status")
    message: str = Field(..., description="Status message or error description")
    timestamp: datetime.datetime = Field(..., description="Processing timestamp")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")

    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "SUCCESS",
                "message": "Payment processed successfully",
                "timestamp": "2024-01-15T10:30:00Z",
                "processing_time_ms": 245
            }
        }


class PaymentStatusRequest(BaseModel):
    """Request model for checking payment status"""
    transaction_id: str = Field(..., description="Transaction ID to check")


class HealthResponse(BaseModel):
    """Health check response model"""
    status: str
    timestamp: datetime.datetime
    version: str
    uptime_seconds: float


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: str
    timestamp: datetime.datetime


# ============= IN-MEMORY STORAGE =============
# Simulating database for demo purposes
payment_store: Dict[str, Dict[str, Any]] = {}
start_time = time.time()


# ============= HELPER FUNCTIONS =============

def simulate_bank_processing(amount: float, card_last4: str) -> tuple[PaymentStatus, str]:
    """
    Simulate bank payment processing.
    Returns (status, message)
    """
    # Simulate processing time (200ms to 2 seconds)
    processing_time = random.uniform(0.2, 2.0)
    time.sleep(processing_time)

    # Random success/failure (80% success rate)
    # For realistic simulation, different failure scenarios

    if random.random() < 0.8:  # 80% success rate
        return PaymentStatus.SUCCESS, f"Payment of ${amount:.2f} processed successfully"

    # Failure scenarios
    failure_reasons = [
        "Insufficient funds in account",
        "Card has been declined by issuer",
        "Transaction exceeds daily limit",
        "Card is expired or invalid",
        "Payment gateway timeout",
        "Suspected fraud detected",
        "Technical error at bank",
        "Invalid CVV provided"
    ]

    return PaymentStatus.FAILED, random.choice(failure_reasons)


def generate_retry_delay(attempt: int) -> float:
    """Calculate retry delay with exponential backoff"""
    return min(2 ** attempt, 30) + random.uniform(0, 1)


# ============= API ENDPOINTS =============

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Payment Processing Microservice",
        "version": "1.0.0",
        "status": "operational",
        "documentation": "/docs",
        "redoc": "/redoc",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for monitoring"""
    uptime = time.time() - start_time
    return HealthResponse(
        status="healthy",
        timestamp=datetime.datetime.now(),
        version="1.0.0",
        uptime_seconds=uptime
    )


@app.post("/process-payment",
          response_model=PaymentResponse,
          status_code=status.HTTP_200_OK,
          responses={
              400: {"model": ErrorResponse, "description": "Invalid request"},
              429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
              503: {"model": ErrorResponse, "description": "Service unavailable"}
          })
async def process_payment(payment: PaymentRequest, background_tasks: BackgroundTasks):
    """
    Process a credit card payment.

    ### Important Security Notes:
    - CVV is used for validation only and NEVER stored
    - Full card numbers are never received or stored
    - Only last 4 digits are used for reference
    - All transactions are logged with unique IDs

    ### Processing Flow:
    1. Validate input format
    2. Simulate bank processing with random outcome
    3. Store transaction result (without CVV)
    4. Return payment status

    ### Success Rate:
    - Approximately 80% of transactions succeed
    - Various failure reasons for realistic simulation
    """

    logger.info(f"Processing payment: Transaction {payment.transaction_id}, Amount ${payment.amount}")
    start_processing = time.time()

    # Input validation
    if payment.amount <= 0:
        processing_time_ms = int((time.time() - start_processing) * 1000)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be greater than 0"
        )

    # CVV validation (simulated)
    if not payment.cvv or len(payment.cvv) < 3:
        processing_time_ms = int((time.time() - start_processing) * 1000)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid CVV provided"
        )

    # Simulate bank processing (with random success/failure)
    try:
        # Run in background to simulate async processing
        status_result, message = simulate_bank_processing(payment.amount, payment.card_last4)

        processing_time_ms = int((time.time() - start_processing) * 1000)

        # Store transaction in memory (for demo)
        payment_store[payment.transaction_id] = {
            "status": status_result.value,
            "amount": payment.amount,
            "card_last4": payment.card_last4,
            "timestamp": datetime.datetime.now().isoformat(),
            "message": message
        }

        # Add background task to clean up old records
        background_tasks.add_task(cleanup_old_records, payment.transaction_id)

        logger.info(f"Payment completed: {payment.transaction_id} - {status_result.value}")

        return PaymentResponse(
            transaction_id=payment.transaction_id,
            status=status_result,
            message=message,
            timestamp=datetime.datetime.now(),
            processing_time_ms=processing_time_ms
        )

    except Exception as e:
        logger.error(f"Payment processing error: {str(e)}")
        processing_time_ms = int((time.time() - start_processing) * 1000)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Payment processing failed: {str(e)}"
        )


@app.get("/payment-status/{transaction_id}", response_model=Dict[str, Any])
async def get_payment_status(transaction_id: str):
    """
    Retrieve the status of a previous payment transaction.

    Returns current status if transaction found, otherwise returns not found.
    """
    if transaction_id in payment_store:
        return {
            "transaction_id": transaction_id,
            "status": payment_store[transaction_id]["status"],
            "message": payment_store[transaction_id]["message"],
            "amount": payment_store[transaction_id]["amount"],
            "timestamp": payment_store[transaction_id]["timestamp"]
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction {transaction_id} not found"
        )


@app.get("/stats", response_model=Dict[str, Any])
async def get_stats():
    """Get payment processing statistics"""
    total = len(payment_store)
    if total == 0:
        return {"total_transactions": 0}

    successful = sum(1 for t in payment_store.values() if t["status"] == "SUCCESS")
    failed = total - successful

    return {
        "total_transactions": total,
        "successful": successful,
        "failed": failed,
        "success_rate": (successful / total * 100) if total > 0 else 0,
        "total_volume": sum(t.get("amount", 0) for t in payment_store.values())
    }


@app.post("/webhook/payment-callback", include_in_schema=False)
async def payment_webhook(payload: Dict[str, Any]):
    """
    Webhook endpoint for external payment notifications.
    (Hidden from documentation - for internal use)
    """
    logger.info(f"Webhook received: {payload}")
    return {"status": "received"}


# ============= BACKGROUND TASKS =============

async def cleanup_old_records(transaction_id: str, max_age_hours: int = 24):
    """
    Background task to clean up old transaction records.
    In production, this would be replaced with a database cleanup job.
    """
    await asyncio.sleep(max_age_hours * 3600)  # Convert hours to seconds
    if transaction_id in payment_store:
        del payment_store[transaction_id]
        logger.info(f"Cleaned up transaction: {transaction_id}")


# ============= ERROR HANDLERS =============

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "detail": str(exc.detail),
            "timestamp": datetime.datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "timestamp": datetime.datetime.now().isoformat()
        }
    )


# ============= MIDDLEWARE =============

from fastapi import Request
import time as time_module


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header to all responses"""
    start_time = time_module.time()
    response = await call_next(request)
    process_time = time_module.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# ============= RATE LIMITING (Simple implementation) =============

rate_limit_store = {}
RATE_LIMIT = 10  # requests per minute
RATE_WINDOW = 60  # seconds


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Simple rate limiting middleware"""
    client_ip = request.client.host
    current_time = time_module.time()

    if client_ip in rate_limit_store:
        # Clean old requests
        rate_limit_store[client_ip] = [
            t for t in rate_limit_store[client_ip]
            if current_time - t < RATE_WINDOW
        ]

        if len(rate_limit_store[client_ip]) >= RATE_LIMIT:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "detail": f"Maximum {RATE_LIMIT} requests per {RATE_WINDOW} seconds",
                    "timestamp": datetime.datetime.now().isoformat()
                }
            )

        rate_limit_store[client_ip].append(current_time)
    else:
        rate_limit_store[client_ip] = [current_time]

    return await call_next(request)


# ============= MAIN EXECUTION =============

if __name__ == "__main__":
    import uvicorn

    print("Starting Payment Processing Microservice...")
    print(f"API Documentation: http://localhost:8001/docs")
    print(f"Redoc Documentation: http://localhost:8001/redoc")
    uvicorn.run(
        "complete_fastapi:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )