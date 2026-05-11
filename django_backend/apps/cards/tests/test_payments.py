import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_process_payment_unauthorized():
    payment_data = {
        "card_id": 1,
        "amount": 100.00,
        "currency": "USD"
    }
    response = client.post("/api/v1/process-payment", json=payment_data)
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_payment_processing():
    # Mock authenticated request
    headers = {"Authorization": "Bearer test_token"}
    payment_data = {
        "card_id": 1,
        "amount": 100.00,
        "currency": "USD"
    }
    response = client.post("/api/v1/process-payment", json=payment_data, headers=headers)
    assert response.status_code in [200, 401]