import pytest
from fastapi.testclient import TestClient
from jose import jwt
from datetime import datetime, timedelta
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from main import app
from app.schemas import PaymentRequest, PaymentResponse, TransactionStatus

# Create test client
client = TestClient(app)

# Secret key for testing (must match Django)
TEST_SECRET_KEY = "django-insecure-key-change-in-production"


def create_test_token(user_id=1, email="test@example.com"):
    """Create a test JWT token"""
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, TEST_SECRET_KEY, algorithm="HS256")


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Payment Processing API", "status": "running"}


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_payment_without_auth():
    """Test payment endpoint without authentication"""
    payment_data = {
        "user_id": 1,
        "card_id": 1,
        "amount": 100.00
    }
    response = client.post("/payments/process", json=payment_data)
    assert response.status_code == 401
    assert "detail" in response.json()


def test_payment_with_invalid_token():
    """Test payment with invalid token"""
    payment_data = {
        "user_id": 1,
        "card_id": 1,
        "amount": 100.00
    }
    response = client.post(
        "/payments/process",
        json=payment_data,
        headers={"Authorization": "Bearer invalid_token_123"}
    )
    assert response.status_code == 401


def test_payment_with_valid_token():
    """Test payment with valid token"""
    token = create_test_token()
    payment_data = {
        "user_id": 1,
        "card_id": 1,
        "amount": 50.00
    }
    response = client.post(
        "/payments/process",
        json=payment_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert "transaction_id" in response.json()
    assert "status" in response.json()
    assert response.json()["amount"] == 50.00


def test_payment_user_mismatch():
    """Test payment with user ID mismatch"""
    token = create_test_token(user_id=1)
    payment_data = {
        "user_id": 2,  # Different user ID
        "card_id": 1,
        "amount": 50.00
    }
    response = client.post(
        "/payments/process",
        json=payment_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403
    assert "User ID mismatch" in response.json()["detail"]


def test_payment_invalid_amount():
    """Test payment with invalid amount"""
    token = create_test_token()

    # Test negative amount
    payment_data = {
        "user_id": 1,
        "card_id": 1,
        "amount": -10.00
    }
    response = client.post(
        "/payments/process",
        json=payment_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 422  # Validation error

    # Test amount exceeding limit
    payment_data["amount"] = 200000
    response = client.post(
        "/payments/process",
        json=payment_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_payment_processor():
    """Test payment processor function"""
    from app.payment_processor import process_payment

    payment_request = PaymentRequest(
        user_id=1,
        card_id=1,
        amount=100.00
    )

    result = await process_payment(payment_request)

    assert isinstance(result, PaymentResponse)
    assert result.transaction_id is not None
    assert result.amount == 100.00
    assert result.status in [TransactionStatus.SUCCESS, TransactionStatus.FAILED]
    assert result.message is not None
    assert result.timestamp is not None


def test_multiple_payments():
    """Test multiple payment requests"""
    token = create_test_token()

    for _ in range(10):
        payment_data = {
            "user_id": 1,
            "card_id": 1,
            "amount": 25.00
        }
        response = client.post(
            "/payments/process",
            json=payment_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["amount"] == 25.00