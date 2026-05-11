from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Transaction(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]

    # Unique identifier
    transaction_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    transaction_reference = models.CharField(max_length=100, unique=True, db_index=True)

    # Relationships
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='transactions', db_index=True)
    card = models.ForeignKey('cards.Card', on_delete=models.SET_NULL,
                             null=True, related_name='transactions')

    # Payment details
    amount = models.DecimalField(max_digits=12, decimal_places=2,
                                 validators=[MinValueValidator(0.01)])
    currency = models.CharField(max_length=3, default='USD')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES,
                              default='PENDING', db_index=True)

    # Additional info
    payment_method = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    # Gateway response
    gateway_response = models.JSONField(null=True, blank=True)
    gateway_response_code = models.CharField(max_length=20, blank=True)
    processing_time_ms = models.IntegerField(null=True, blank=True)

    # FastAPI integration
    fastapi_transaction_id = models.IntegerField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status', 'created_at']),
            models.Index(fields=['transaction_reference']),
            models.Index(fields=['status', 'created_at']),
        ]

    def __str__(self):
        return f"{self.transaction_reference} - {self.amount} {self.currency} - {self.status}"

    def mark_as_success(self):
        """Mark transaction as successful"""
        from django.utils import timezone
        self.status = 'SUCCESS'
        self.completed_at = timezone.now()
        self.save()

    def mark_as_failed(self, error_message=None):
        """Mark transaction as failed"""
        from django.utils import timezone
        self.status = 'FAILED'
        if error_message:
            self.error_message = error_message
        self.completed_at = timezone.now()
        self.save()


class AdminLog(models.Model):
    ACTION_CHOICES = [
        ('VIEW', 'View'),
        ('EXPORT', 'Export'),
        ('EDIT', 'Edit'),
        ('DELETE', 'Delete'),
        ('APPROVE', 'Approve'),
        ('REJECT', 'Reject'),
    ]

    admin_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name='admin_actions')
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    resource_type = models.CharField(max_length=50)  # User, Card, Transaction
    resource_id = models.IntegerField()
    resource_name = models.CharField(max_length=200, blank=True)
    details = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'admin_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['admin_user', 'created_at']),
            models.Index(fields=['resource_type', 'resource_id']),
        ]

    def __str__(self):
        return f"{self.admin_user.username} - {self.action} - {self.resource_type} - {self.created_at}"