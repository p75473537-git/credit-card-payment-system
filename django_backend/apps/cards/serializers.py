from rest_framework import serializers
from .models import Card
import re


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ['id', 'card_holder_name', 'masked_card_number', 'last_four_digits',
                  'card_type', 'expiry_month', 'expiry_year', 'is_active', 'created_at']
        read_only_fields = ['id', 'masked_card_number', 'last_four_digits', 'created_at']


class AddCardSerializer(serializers.Serializer):
    card_number = serializers.CharField(max_length=19)
    card_holder_name = serializers.CharField(max_length=100)
    expiry_month = serializers.CharField(max_length=2)
    expiry_year = serializers.CharField(max_length=4)
    cvv = serializers.CharField(max_length=4, write_only=True)
    card_type = serializers.ChoiceField(choices=Card.CARD_TYPES)

    def validate_card_number(self, value):
        # Remove spaces
        card_num = value.replace(' ', '')

        # Check if it's numeric
        if not card_num.isdigit():
            raise serializers.ValidationError("Card number must contain only digits.")

        # Check length (15-16 digits)
        if len(card_num) not in [15, 16]:
            raise serializers.ValidationError("Card number must be 15 or 16 digits.")

        # Luhn Algorithm validation
        if not self.luhn_checksum(card_num):
            raise serializers.ValidationError("Invalid card number.")

        return card_num

    def validate_expiry_month(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Month must be digits.")
        month = int(value)
        if month < 1 or month > 12:
            raise serializers.ValidationError("Month must be between 01 and 12.")
        return value.zfill(2)

    def validate_expiry_year(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Year must be digits.")
        year = int(value)
        current_year = 2026  # You can get from datetime
        if year < current_year or year > current_year + 10:
            raise serializers.ValidationError(f"Year must be between {current_year} and {current_year + 10}.")
        return value

    def validate_cvv(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("CVV must contain only digits.")
        if len(value) not in [3, 4]:
            raise serializers.ValidationError("CVV must be 3 or 4 digits.")
        return value

    def luhn_checksum(self, card_number):
        """Validate card number using Luhn algorithm"""

        def digits_of(n):
            return [int(d) for d in str(n)]

        digits = digits_of(card_number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d * 2))
        return checksum % 10 == 0

    def create(self, validated_data):
        # Remove CVV before processing (not stored)
        validated_data.pop('cvv')
        card_number = validated_data.pop('card_number')

        # Create masked version
        masked, last_four = Card.mask_card_number(card_number)

        # Create card instance
        card = Card.objects.create(
            user=self.context['request'].user,
            masked_card_number=masked,
            last_four_digits=last_four,
            **validated_data
        )
        return card