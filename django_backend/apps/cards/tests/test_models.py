from django.test import TestCase
from apps.authentication.models import User
from apps.cards.models import Card


class CardModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPassword123!'
        )

    def test_create_card_with_encryption(self):
        card = Card(
            user=self.user,
            card_type='CREDIT',
            expiry_month='12',
            expiry_year='2025',
            card_holder_name='TEST USER'
        )
        card.save_card_number('4111111111111111')
        card.save()

        self.assertEqual(card.last_four, '1111')
        self.assertEqual(card.masked_number, '**** **** **** 1111')
        self.assertEqual(card.card_brand, 'VISA')
        self.assertNotEqual(card.encrypted_data, '4111111111111111')

    def test_card_detection(self):
        visa_card = Card.detect_card_brand('4111111111111111')
        mc_card = Card.detect_card_brand('5111111111111111')
        amex_card = Card.detect_card_brand('371111111111111')

        self.assertEqual(visa_card, 'VISA')
        self.assertEqual(mc_card, 'MASTERCARD')
        self.assertEqual(amex_card, 'AMEX')