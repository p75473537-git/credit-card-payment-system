import pytest
from django.urls import reverse
from rest_framework import status
from unittest.mock import patch, Mock
import requests


class TestPaymentProcessing:
    """Test payment processing endpoints"""

    @pytest.mark.django_db
    def test_process_payment_success(self, authenticated_client, test_card, sample_payment_data):
        """Test successful payment processing"""
        client, user = authenticated_client
        url = reverse('process-payment')
        sample_payment_data['card_id'] = test_card.id

        # Mock FastAPI response
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 202
            mock_response.json.return_value = {
                'transaction_id': 1,
                'transaction_reference': 'TEST123'
            }
            mock_post.return_value = mock_response

            response = client.post(url, sample_payment_data, format='json')

            assert response.status_code == status.HTTP_202_ACCEPTED
            assert response.data['success'] == True
            assert 'transaction_id' in response.data['data']

    @pytest.mark.django_db
    def test_process_payment_invalid_card(self, authenticated_client, sample_payment_data):
        """Test payment with invalid card ID"""
        client, user = authenticated_client
        url = reverse('process-payment')
        sample_payment_data['card_id'] = 99999  # Non-existent card

        response = client.post(url, sample_payment_data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'errors' in response.data

    @pytest.mark.django_db
    def test_process_payment_invalid_amount(self, authenticated_client, test_card, sample_payment_data):
        """Test payment with invalid amount"""
        client, user = authenticated_client
        url = reverse('process-payment')
        sample_payment_data['card_id'] = test_card.id
        sample_payment_data['amount'] = -100  # Negative amount

        response = client.post(url, sample_payment_data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.django_db
    def test_process_payment_missing_cvv(self, authenticated_client, test_card, sample_payment_data):
        """Test payment without CVV"""
        client, user = authenticated_client
        url = reverse('process-payment')
        sample_payment_data['card_id'] = test_card.id
        del sample_payment_data['cvv']

        response = client.post(url, sample_payment_data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.django_db
    def test_get_transaction_history(self, authenticated_client, test_transaction):
        """Test getting transaction history"""
        client, user = authenticated_client
        url = reverse('transaction-history')
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'transactions' in response.data['data']

    @pytest.mark.django_db
    def test_get_transaction_history_with_filters(self, authenticated_client, test_transaction):
        """Test transaction history with filters"""
        client, user = authenticated_client
        url = reverse('transaction-history')
        response = client.get(url, {'status': 'SUCCESS'})

        assert response.status_code == status.HTTP_200_OK

    @pytest.mark.django_db
    def test_get_transaction_history_pagination(self, authenticated_client):
        """Test transaction history pagination"""
        from tests.factories import TransactionFactory

        client, user = authenticated_client
        # Create multiple transactions
        for _ in range(25):
            TransactionFactory(user=user)

        url = reverse('transaction-history')
        response = client.get(url, {'page': 1, 'page_size': 10})

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']['transactions']) <= 10
        assert 'pagination' in response.data['data']


class TestFastAPIPaymentSimulator:
    """Test FastAPI payment simulator"""

    @pytest.mark.django_db
    def test_payment_simulator_success(self):
        """Test payment simulator success scenario"""
        from fastapi_payment.payment_simulator import PaymentGatewaySimulator

        simulator = PaymentGatewaySimulator()
        success, message, data = simulator.process_payment(100.00, '123')

        # Should be either success or failure
        assert isinstance(success, bool)
        assert isinstance(message, str)
        assert 'processing_time_ms' in data

    @pytest.mark.django_db
    def test_payment_simulator_invalid_cvv(self):
        """Test payment simulator with invalid CVV"""
        from fastapi_payment.payment_simulator import PaymentGatewaySimulator

        simulator = PaymentGatewaySimulator()
        success, message, data = simulator.process_payment(100.00, '12')

        assert success == False
        assert 'Invalid CVV' in message