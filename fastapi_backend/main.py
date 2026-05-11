from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timedelta
import jwt
import hashlib
import secrets
from passlib.context import CryptContext
import uvicorn

# ==================== Security Setup ====================
security = HTTPBearer()

# Use sha256_crypt instead of bcrypt to avoid length limitations
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto", sha256_crypt__default_rounds=10000)
SECRET_KEY = "your-secret-key-change-in-production-12345"
ALGORITHM = "HS256"

# ==================== Database Models (In-memory for demo) ====================
users_db = {}
cards_db = {}
transactions_db = {}
user_counter = 1
card_counter = 1
transaction_counter = 1


# ==================== Pydantic Schemas ====================

class UserRegister(BaseModel):
    username: str
    email: str
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    created_at: datetime


class CardAdd(BaseModel):
    card_number: str
    card_holder: str
    expiry_month: int
    expiry_year: int
    cvv: str
    card_type: str = "CREDIT"


class CardResponse(BaseModel):
    id: int
    masked_number: str
    card_holder: str
    expiry_month: int
    expiry_year: int
    card_type: str
    is_active: bool


class PaymentRequest(BaseModel):
    card_id: int
    amount: float
    description: Optional[str] = None


class PaymentResponse(BaseModel):
    transaction_id: int
    status: str
    amount: float
    message: str
    timestamp: datetime


class TransactionResponse(BaseModel):
    id: int
    card_id: int
    amount: float
    status: str
    description: Optional[str]
    created_at: datetime


class DashboardSummary(BaseModel):
    today_amount: float
    today_count: int
    total_amount: float
    total_transactions: int
    success_rate: float


# ==================== Helper Functions ====================

def mask_card_number(card_number: str) -> str:
    """Mask card number to show only last 4 digits"""
    return f"**** **** **** {card_number[-4:]}"


def create_access_token(data: dict):
    """Create JWT token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        if user_id is None or user_id not in users_db:
            raise HTTPException(status_code=401, detail="Invalid token")
        return users_db[user_id]
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ==================== FastAPI App Setup ====================

app = FastAPI(
    title="Credit Card Payment System API",
    description="Complete payment processing system with card management",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS for Tailwind frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Root Endpoint ====================

@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "service": "Credit Card Payment System",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "auth": {
                "login": "POST /auth/login",
                "register": "POST /users/register"
            },
            "users": {
                "current_user": "GET /users/me"
            },
            "cards": {
                "add": "POST /cards/add/",
                "list": "GET /cards/"
            },
            "transactions": {
                "list": "GET /transactions/"
            },
            "payments": {
                "make": "POST /payments/make/"
            },
            "dashboard": {
                "summary": "GET /dashboard/summary/"
            },
            "docs": "/api/docs"
        }
    }


# ==================== Auth Endpoints ====================

@app.post("/auth/login")
async def login_user(login_data: UserLogin):
    """Login user - POST /auth/login"""
    # Find user by username
    user = None
    for uid, u in users_db.items():
        if u["username"] == login_data.username:
            user = u
            break

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Verify password
    if pwd_context.verify(login_data.password, user["password"]):
        token = create_access_token({"user_id": user["id"]})
        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"]
            }
        }
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@app.post("/users/register")
async def register_user(user_data: UserRegister):
    """Register user - POST /users/register"""
    global user_counter

    # Validate password length
    if len(user_data.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")

    # Check if username exists
    for user in users_db.values():
        if user["username"] == user_data.username:
            raise HTTPException(status_code=400, detail="Username already exists")
        if user["email"] == user_data.email:
            raise HTTPException(status_code=400, detail="Email already exists")

    try:
        # Truncate password if needed (though sha256_crypt doesn't have this issue)
        password = user_data.password[:72] if len(user_data.password) > 72 else user_data.password

        # Create new user
        new_user = {
            "id": user_counter,
            "username": user_data.username,
            "email": user_data.email,
            "full_name": user_data.full_name or user_data.username,
            "password": pwd_context.hash(password),
            "created_at": datetime.now()
        }
        users_db[user_counter] = new_user
        user_counter += 1

        # Generate token
        token = create_access_token({"user_id": new_user["id"]})

        return {
            "message": "User registered successfully",
            "user": {
                "id": new_user["id"],
                "username": new_user["username"],
                "email": new_user["email"],
                "full_name": new_user["full_name"],
                "created_at": new_user["created_at"]
            },
            "access_token": token,
            "token_type": "bearer"
        }
    except Exception as e:
        print(f"Error during registration: {e}")
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@app.get("/users/me")
async def get_current_user(current_user: dict = Depends(verify_token)):
    """Get current user - GET /users/me"""
    return {
        "user": {
            "id": current_user["id"],
            "username": current_user["username"],
            "email": current_user["email"],
            "full_name": current_user["full_name"],
            "created_at": current_user["created_at"]
        },
        "message": "User retrieved successfully"
    }


# ==================== Cards Endpoints ====================

@app.post("/cards/add/")
async def add_card(card_data: CardAdd, current_user: dict = Depends(verify_token)):
    """Add a new card - POST /cards/add/"""
    global card_counter

    # Validate card number
    if not card_data.card_number.isdigit() or len(card_data.card_number) != 16:
        raise HTTPException(status_code=400, detail="Invalid card number")

    # Validate CVV
    if not card_data.cvv.isdigit() or len(card_data.cvv) not in [3, 4]:
        raise HTTPException(status_code=400, detail="Invalid CVV")

    # Validate expiry date
    current_year = datetime.now().year
    current_month = datetime.now().month

    if card_data.expiry_year < current_year or (
            card_data.expiry_year == current_year and card_data.expiry_month < current_month):
        raise HTTPException(status_code=400, detail="Card has expired")

    # Create new card (don't store full card number)
    new_card = {
        "id": card_counter,
        "user_id": current_user["id"],
        "masked_number": f"**** **** **** {card_data.card_number[-4:]}",
        "card_holder": card_data.card_holder.upper(),
        "expiry_month": card_data.expiry_month,
        "expiry_year": card_data.expiry_year,
        "card_type": card_data.card_type,
        "is_active": True,
        "created_at": datetime.now()
    }
    cards_db[card_counter] = new_card
    card_counter += 1

    return {
        "message": "Card added successfully",
        "card": {
            "id": new_card["id"],
            "masked_number": new_card["masked_number"],
            "card_holder": new_card["card_holder"],
            "expiry_month": new_card["expiry_month"],
            "expiry_year": new_card["expiry_year"],
            "card_type": new_card["card_type"],
            "is_active": new_card["is_active"]
        }
    }


@app.get("/cards/")
async def get_cards(current_user: dict = Depends(verify_token)):
    """View all cards - GET /cards/"""
    user_cards = [card for card in cards_db.values() if card["user_id"] == current_user["id"] and card["is_active"]]

    return {
        "cards": [
            {
                "id": card["id"],
                "masked_number": card["masked_number"],
                "card_holder": card["card_holder"],
                "expiry_month": card["expiry_month"],
                "expiry_year": card["expiry_year"],
                "card_type": card["card_type"],
                "is_active": card["is_active"]
            }
            for card in user_cards
        ],
        "total": len(user_cards)
    }


@app.delete("/cards/{card_id}")
async def delete_card(card_id: int, current_user: dict = Depends(verify_token)):
    """Delete a card"""
    card = cards_db.get(card_id)
    if not card or card["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Card not found")

    cards_db[card_id]["is_active"] = False
    return {"message": "Card deleted successfully"}


# ==================== Payments Endpoint ====================

@app.post("/payments/make/")
async def make_payment(
        payment: PaymentRequest,
        current_user: dict = Depends(verify_token)
):
    """Make a payment - POST /payments/make/"""
    global transaction_counter

    # Check if card exists and belongs to user
    card = cards_db.get(payment.card_id)
    if not card or card["user_id"] != current_user["id"] or not card["is_active"]:
        raise HTTPException(status_code=404, detail="Card not found")

    # Validate amount
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

    # Simulate payment processing (80% success rate)
    import random
    import time

    # Simulate processing delay
    processing_time = random.uniform(0.5, 1.5)

    is_success = random.random() < 0.8
    status = "SUCCESS" if is_success else "FAILED"
    message = "Payment processed successfully" if is_success else "Payment failed - insufficient funds"

    # Create transaction record
    new_transaction = {
        "id": transaction_counter,
        "user_id": current_user["id"],
        "card_id": payment.card_id,
        "amount": payment.amount,
        "status": status,
        "description": payment.description,
        "created_at": datetime.now()
    }
    transactions_db[transaction_counter] = new_transaction
    transaction_counter += 1

    return {
        "transaction_id": new_transaction["id"],
        "status": status,
        "amount": payment.amount,
        "message": message,
        "timestamp": new_transaction["created_at"]
    }


# ==================== Transactions Endpoint ====================

@app.get("/transactions/")
async def get_transactions(
        current_user: dict = Depends(verify_token),
        limit: int = 50,
        skip: int = 0
):
    """View all transactions - GET /transactions/"""
    user_transactions = [
        trans for trans in transactions_db.values()
        if trans["user_id"] == current_user["id"]
    ]
    user_transactions.sort(key=lambda x: x["created_at"], reverse=True)

    total = len(user_transactions)
    transactions = user_transactions[skip:skip + limit]

    # Calculate totals
    total_amount = sum(t["amount"] for t in user_transactions if t["status"] == "SUCCESS")
    successful = len([t for t in user_transactions if t["status"] == "SUCCESS"])

    return {
        "transactions": [
            {
                "id": t["id"],
                "card_id": t["card_id"],
                "amount": t["amount"],
                "status": t["status"],
                "description": t["description"],
                "created_at": t["created_at"]
            }
            for t in transactions
        ],
        "total": total,
        "summary": {
            "total_amount": total_amount,
            "successful_transactions": successful,
            "failed_transactions": total - successful,
            "success_rate": (successful / total * 100) if total > 0 else 0
        }
    }


# ==================== Dashboard Endpoint ====================

@app.get("/dashboard/summary/")
async def get_dashboard_summary(current_user: dict = Depends(verify_token)):
    """Daily payment summary - GET /dashboard/summary/"""
    today = datetime.now().date()

    # Get user's transactions
    user_transactions = [t for t in transactions_db.values() if t["user_id"] == current_user["id"]]

    # Today's transactions
    today_transactions = [t for t in user_transactions if t["created_at"].date() == today]
    today_successful = [t for t in today_transactions if t["status"] == "SUCCESS"]

    total_transactions = len(user_transactions)
    successful_transactions = len([t for t in user_transactions if t["status"] == "SUCCESS"])

    return {
        "today_amount": sum(t["amount"] for t in today_successful),
        "today_count": len(today_successful),
        "total_amount": sum(t["amount"] for t in user_transactions if t["status"] == "SUCCESS"),
        "total_transactions": total_transactions,
        "success_rate": (successful_transactions / total_transactions * 100) if total_transactions > 0 else 0
    }


# ==================== Health Check ====================

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001, reload=True)