import pytest
from django.urls import reverse
from rest_framework import status
from apps.cards.models import Card


class TestCardManagement:
    """Test card management endpoints"""

    @pytest.mark.django_db
    def test_add_card_success(self, authenticated_client, sample_card_data):
        """Test adding a new card successfully"""
        client, user = authenticated_client
        url = reverse('add-card')
        response = client.post(url, sample_card_data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] == True
        assert 'masked_card_number' in response.data['data']
        assert response.data['data']['last_four_digits'] == '1111'

    @pytest.mark.django_db
    def test_add_card_invalid_number(self, authenticated_client, sample_card_data):
        """Test adding card with invalid number"""
        client, user = authenticated_client
        url = reverse('add-card')
        sample_card_data['card_number'] = '1234567890123456'  # Invalid number
        response = client.post(url, sample_card_data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'errors' in response.data

    @pytest.mark.django_db
    def test_add_card_expired_year(self, authenticated_client, sample_card_data):
        """Test adding card with expired year"""
        client, user = authenticated_client
        url = reverse('add-card')
        sample_card_data['expiry_year'] = '2020'
        response = client.post(url, sample_card_data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.django_db
    def test_list_cards_empty(self, authenticated_client):
        """Test listing cards when none exist"""
        client, user = authenticated_client
        url = reverse('list-cards')
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 0
        assert response.data['data'] == []

    @pytest.mark.django_db
    def test_list_cards_with_cards(self, authenticated_client, test_card):
        """Test listing cards when cards exist"""
        client, user = authenticated_client
        url = reverse('list-cards')
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] >= 1

    @pytest.mark.django_db
    def test_delete_card_success(self, authenticated_client, test_card):
        """Test deleting a card"""
        client, user = authenticated_client
        url = reverse('delete-card', kwargs={'card_id': test_card.id})
        response = client.delete(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] == True

        # Verify card is soft deleted
        test_card.refresh_from_db()
        assert test_card.is_active == False

    @pytest.mark.django_db
    def test_delete_card_not_owner(self, authenticated_client, test_card):
        """Test deleting card belonging to another user"""
        client, user = authenticated_client
        # Create card for different user
        from tests.factories import CardFactory, UserFactory
        other_user = UserFactory()
        other_card = CardFactory(user=other_user)

        url = reverse('delete-card', kwargs={'card_id': other_card.id})
        response = client.delete(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.django_db
    def test_card_number_masking(self, authenticated_client, sample_card_data):
        """Test that card numbers are properly masked"""
        client, user = authenticated_client
        url = reverse('add-card')
        response = client.post(url, sample_card_data, format='json')

        masked = response.data['data']['masked_card_number']
        assert '****' in masked
        assert sample_card_data['card_number'][-4:] in masked
        assert sample_card_data['card_number'][:-4] not in masked

    @pytest.mark.django_db
    def test_cvv_not_stored(self, authenticated_client, sample_card_data):
        """Test that CVV is not stored in database"""
        client, user = authenticated_client
        url = reverse('add-card')
        response = client.post(url, sample_card_data, format='json')

        card = Card.objects.get(id=response.data['data']['id'])
        # Check that CVV is not a field in card model
        assert not hasattr(card, 'cvv')