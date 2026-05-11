import pytest
from django.urls import reverse
from rest_framework import status
from apps.authentication.models import User


class TestAuthentication:
    """Test authentication endpoints"""

    @pytest.mark.django_db
    def test_user_registration_success(self, api_client):
        """Test successful user registration"""
        url = reverse('register')
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
            'phone_number': '+1234567890'
        }
        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] == True
        assert 'access' in response.data['data']['tokens']
        assert User.objects.filter(username='testuser').exists()

    @pytest.mark.django_db
    def test_user_registration_password_mismatch(self, api_client):
        """Test registration with password mismatch"""
        url = reverse('register')
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'DifferentPass123!',
        }
        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'password' in response.data['errors']

    @pytest.mark.django_db
    def test_user_registration_duplicate_email(self, api_client, test_user):
        """Test registration with existing email"""
        url = reverse('register')
        data = {
            'username': 'newuser',
            'email': test_user.email,
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        }
        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data['errors']

    @pytest.mark.django_db
    def test_user_login_success(self, api_client, test_user):
        """Test successful login"""
        url = reverse('login')
        data = {
            'username': test_user.username,
            'password': 'TestPass123!'
        }
        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] == True
        assert 'access' in response.data['data']['tokens']

    @pytest.mark.django_db
    def test_user_login_invalid_credentials(self, api_client, test_user):
        """Test login with invalid credentials"""
        url = reverse('login')
        data = {
            'username': test_user.username,
            'password': 'WrongPassword123!'
        }
        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.data['success'] == False

    @pytest.mark.django_db
    def test_user_logout_success(self, authenticated_client):
        """Test successful logout"""
        client, user = authenticated_client
        url = reverse('logout')
        response = client.post(url, format='json')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] == True

    @pytest.mark.django_db
    def test_get_profile_authenticated(self, authenticated_client):
        """Test getting user profile with authentication"""
        client, user = authenticated_client
        url = reverse('profile')
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['username'] == user.username

    @pytest.mark.django_db
    def test_get_profile_unauthenticated(self, api_client):
        """Test getting profile without authentication"""
        url = reverse('profile')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.django_db
    def test_update_profile(self, authenticated_client):
        """Test updating user profile"""
        client, user = authenticated_client
        url = reverse('profile')
        data = {
            'email': 'updated@example.com',
            'phone_number': '+9876543210'
        }
        response = client.put(url, data, format='json')

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.email == 'updated@example.com'