from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.cards.models import Card
from apps.transactions.models import Transaction, AdminLog
from datetime import datetime, timedelta

User = get_user_model()


class UserAdminSerializer(serializers.ModelSerializer):
    total_transactions = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()
    cards_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone_number', 'is_active', 'is_staff',
                  'is_superuser', 'date_joined', 'last_login', 'total_transactions',
                  'total_spent', 'cards_count']
        read_only_fields = ['id', 'date_joined', 'last_login']

    def get_total_transactions(self, obj):
        return Transaction.objects.filter(user=obj).count()

    def get_total_spent(self, obj):
        total = Transaction.objects.filter(user=obj, status='SUCCESS').aggregate(
            total=models.Sum('amount')
        )['total']
        return float(total) if total else 0

    def get_cards_count(self, obj):
        return Card.objects.filter(user=obj, is_active=True).count()


class CardAdminSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Card
        fields = ['id', 'user', 'user_name', 'user_email', 'card_holder_name',
                  'masked_card_number', 'last_four_digits', 'card_type',
                  'expiry_month', 'expiry_year', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class TransactionAdminSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    card_last_four = serializers.CharField(source='card.last_four_digits', read_only=True, allow_null=True)

    class Meta:
        model = Transaction
        fields = ['id', 'transaction_reference', 'user', 'user_name', 'user_email',
                  'card', 'card_last_four', 'amount', 'currency', 'status',
                  'description', 'error_message', 'processing_time_ms',
                  'created_at', 'completed_at']
        read_only_fields = ['id', 'transaction_reference', 'created_at']


class AdminLogSerializer(serializers.ModelSerializer):
    admin_name = serializers.CharField(source='admin_user.username', read_only=True)

    class Meta:
        model = AdminLog
        fields = ['id', 'admin_user', 'admin_name', 'action', 'resource_type',
                  'resource_id', 'resource_name', 'details', 'ip_address',
                  'created_at']


class DashboardStatsSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    total_cards = serializers.IntegerField()
    active_cards = serializers.IntegerField()
    total_transactions = serializers.IntegerField()
    successful_transactions = serializers.IntegerField()
    failed_transactions = serializers.IntegerField()
    pending_transactions = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
    average_transaction = serializers.DecimalField(max_digits=15, decimal_places=2)
    success_rate = serializers.FloatField()


class DailyStatsSerializer(serializers.Serializer):
    date = serializers.DateField()
    transactions_count = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    unique_users = serializers.IntegerField()