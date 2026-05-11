from django.db import models
from django.contrib.auth import get_user_model
from cryptography.fernet import Fernet
from django.conf import settings
import hashlib
import os

User = get_user_model()


class Card(models.Model):
    CARD_TYPES = [
        ('CREDIT', 'Credit Card'),
        ('DEBIT', 'Debit Card'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cards')
    card_type = models.CharField(max_length=10, choices=CARD_TYPES)
    card_holder_name = models.CharField(max_length=100)
    masked_number = models.CharField(max_length=20)  # e.g., **** **** **** 1234
    last_four = models.CharField(max_length=4)
    expiry_month = models.CharField(max_length=2)
    expiry_year = models.CharField(max_length=4)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Encrypted storage (actual card number)
    _encrypted_card_number = models.TextField(db_column='encrypted_card_number')

    @property
    def card_number(self):
        """Decrypt card number"""
        f = Fernet(settings.ENCRYPTION_KEY)
        return f.decrypt(self._encrypted_card_number.encode()).decode()

    @card_number.setter
    def card_number(self, value):
        """Encrypt card number before storing"""
        f = Fernet(settings.ENCRYPTION_KEY)
        self._encrypted_card_number = f.encrypt(value.encode()).decode()
        # Generate masked version
        self.last_four = value[-4:]
        self.masked_number = f"**** **** **** {self.last_four}"

    class Meta:
        db_table = 'cards'

    def __str__(self):
        return f"{self.user.username} - {self.masked_number}"