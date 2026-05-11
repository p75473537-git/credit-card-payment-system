from rest_framework import serializers
from .models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    formatted_amount = serializers.SerializerMethodField()
    formatted_date = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = ('id', 'transaction_id', 'amount', 'formatted_amount', 'currency',
                  'status', 'description', 'card_last_four', 'card_type',
                  'created_at', 'formatted_date', 'updated_at', 'completed_at')
        read_only_fields = ('id', 'transaction_id', 'created_at', 'updated_at', 'completed_at')

    def get_formatted_amount(self, obj):
        return f"{obj.currency} {obj.amount:.2f}"

    def get_formatted_date(self, obj):
        return obj.created_at.strftime("%Y-%m-%d %H:%M:%S")


class CreateTransactionSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)
    currency = serializers.CharField(max_length=3, default='USD')
    description = serializers.CharField(required=False, allow_blank=True)
    card_last_four = serializers.CharField(max_length=4)
    card_type = serializers.CharField(max_length=20, required=False, allow_blank=True)