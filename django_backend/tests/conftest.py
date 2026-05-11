import pytest
from django.test import Client
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from .factories import UserFactory, AdminFactory, CardFactory, TransactionFactory

@pytest.fixture
def api_client():
    """Return API client"""
    return APIClient()

@pytest.fixture
def authenticated_client():
    """Return authenticated API client"""
    client = APIClient()
    user = UserFactory()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client, user

@pytest.fixture
def admin_client():
    """Return admin authenticated client"""
    client = APIClient()
    admin = AdminFactory()
    refresh = RefreshToken.for_user(admin)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client, admin

@pytest.fixture
def test_user():
    """Create test user"""
    return UserFactory()

@pytest.fixture
def test_card(test_user):
    """Create test card"""
    return CardFactory(user=test_user)

@pytest.fixture
def test_transaction(test_user, test_card):
    """Create test transaction"""
    return TransactionFactory(user=test_user, card=test_card)

@pytest.fixture
def sample_card_data():
    """Sample card data for testing"""
    return {
        "card_number": "4111111111111111",
        "card_holder_name": "TEST USER",
        "expiry_month": "12",
        "expiry_year": "2028",
        "cvv": "123",
        "card_type": "CREDIT"
    }

@pytest.fixture
def sample_payment_data():
    """Sample payment data for testing"""
    return {
        "card_id": 1,
        "amount": 100.00,
        "currency": "USD",
        "cvv": "123",
        "description": "Test payment"
    }