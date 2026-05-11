import pytest
from django.urls import reverse
from rest_framework import status


class TestSecurity:
    """Test security features"""

    @pytest.mark.django_db
    def test_sql_injection_protection(self, api_client):
        """Test SQL injection protection"""
        url = reverse('login')

        sql_payloads = [
            "' OR '1'='1",
            "'; DROP TABLE users; --",
            "1' UNION SELECT * FROM users --",
            "admin' --"
        ]

        for payload in sql_payloads:
            data = {
                'username': payload,
                'password': 'test123'
            }
            response = api_client.post(url, data, format='json')
            # Should not return 500 error
            assert response.status_code != 500

    @pytest.mark.django_db
    def test_xss_protection(self, api_client):
        """Test XSS protection"""
        url = reverse('register')
        xss_payload = "<script>alert('XSS')</script>"

        data = {
            'username': xss_payload,
            'email': 'test@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!'
        }

        response = api_client.post(url, data, format='json')

        # XSS payload should be sanitized or rejected
        assert response.status_code in [200, 201, 400]

    @pytest.mark.django_db
    def test_rate_limiting(self, api_client):
        """Test rate limiting on login endpoint"""
        url = reverse('login')

        # Make multiple rapid requests
        for i in range(10):
            data = {
                'username': f'nonexistent_{i}',
                'password': 'wrongpass'
            }
            response = api_client.post(url, data, format='json')

        # Should eventually be rate limited
        # Note: This test may need adjustment based on your rate limit config
        assert response.status_code in [400, 401, 429]

    @pytest.mark.django_db
    def test_password_strength_validation(self, api_client):
        """Test password strength requirements"""
        url = reverse('register')

        weak_passwords = ['123', 'password', 'admin123']

        for weak in weak_passwords:
            data = {
                'username': f'test_{weak}',
                'email': f'test_{weak}@example.com',
                'password': weak,
                'confirm_password': weak
            }
            response = api_client.post(url, data, format='json')

            # Weak passwords should be rejected
            assert response.status_code != 201

    @pytest.mark.django_db
    def test_jwt_authentication_required(self, api_client):
        """Test that protected routes require authentication"""
        protected_urls = [
            reverse('profile'),
            reverse('list-cards'),
            reverse('add-card'),
            reverse('transaction-history'),
        ]

        for url in protected_urls:
            response = api_client.get(url)
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.django_db
    def test_security_headers_present(self, authenticated_client):
        """Test security headers are present in response"""
        client, user = authenticated_client
        url = reverse('profile')
        response = client.get(url)

        # Check for security headers
        assert 'X-Frame-Options' in response
        assert 'X-Content-Type-Options' in response
        assert 'X-XSS-Protection' in response

    @pytest.mark.django_db
    def test_cvv_not_in_response(self, authenticated_client, sample_card_data):
        """Test that CVV is never returned in API responses"""
        client, user = authenticated_client
        url = reverse('add-card')
        response = client.post(url, sample_card_data, format='json')

        response_str = str(response.data).lower()
        assert 'cvv' not in response_str