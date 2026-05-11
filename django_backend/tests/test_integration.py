import pytest
from django.urls import reverse
from rest_framework import status
from unittest.mock import patch, Mock


class TestIntegration:
    """End-to-end integration tests"""

    @pytest.mark.django_db
    def test_full_user_flow(self, api_client):
        """Test complete user journey"""

        # 1. Register user
        register_url = reverse('register')
        user_data = {
            'username': 'integration_user',
            'email': 'integration@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
            'phone_number': '+1234567890'
        }
        register_response = api_client.post(register_url, user_data, format='json')
        assert register_response.status_code == status.HTTP_201_CREATED

        # 2. Login
        login_url = reverse('login')
        login_data = {
            'username': 'integration_user',
            'password': 'StrongPass123!'
        }
        login_response = api_client.post(login_url, login_data, format='json')
        assert login_response.status_code == status.HTTP_200_OK

        access_token = login_response.data['data']['tokens']['access']
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

        # 3. Add card
        card_url = reverse('add-card')
        card_data = {
            'card_number': '4111111111111111',
            'card_holder_name': 'INTEGRATION USER',
            'expiry_month': '12',
            'expiry_year': '2028',
            'cvv': '123',
            'card_type': 'CREDIT'
        }
        card_response = api_client.post(card_url, card_data, format='json')
        assert card_response.status_code == status.HTTP_201_CREATED
        card_id = card_response.data['data']['id']

        # 4. Process payment
        payment_url = reverse('process-payment')
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 202
            mock_response.json.return_value = {
                'transaction_id': 1,
                'transaction_reference': 'INT_TEST_123'
            }
            mock_post.return_value = mock_response

            payment_data = {
                'card_id': card_id,
                'amount': 50.00,
                'currency': 'USD',
                'cvv': '123',
                'description': 'Integration test payment'
            }
            payment_response = api_client.post(payment_url, payment_data, format='json')
            assert payment_response.status_code == status.HTTP_202_ACCEPTED

        # 5. View transactions
        transactions_url = reverse('transaction-history')
        transactions_response = api_client.get(transactions_url)
        assert transactions_response.status_code == status.HTTP_200_OK

        # 6. View cards
        cards_url = reverse('list-cards')
        cards_response = api_client.get(cards_url)
        assert cards_response.status_code == status.HTTP_200_OK
        assert len(cards_response.data['data']) >= 1

        # 7. Delete card
        delete_url = reverse('delete-card', kwargs={'card_id': card_id})
        delete_response = api_client.delete(delete_url)
        assert delete_response.status_code == status.HTTP_200_OK

        # 8. Logout
        logout_url = reverse('logout')
        logout_response = api_client.post(logout_url, format='json')
        assert logout_response.status_code == status.HTTP_200_OK

    @pytest.mark.django_db
    def test_admin_flow(self, api_client):
        """Test admin user journey"""

        # Create admin user directly
        from tests.factories import AdminFactory
        admin = AdminFactory(username='admin_test', password='AdminPass123!')

        # Login as admin
        login_url = reverse('login')
        login_response = api_client.post(login_url, {
            'username': 'admin_test',
            'password': 'AdminPass123!'
        }, format='json')
        assert login_response.status_code == status.HTTP_200_OK

        access_token = login_response.data['data']['tokens']['access']
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

        # Access admin dashboard
        admin_url = reverse('admin-dashboard')
        response = api_client.get(admin_url)
        assert response.status_code == status.HTTP_200_OK
        assert 'data' in response.data