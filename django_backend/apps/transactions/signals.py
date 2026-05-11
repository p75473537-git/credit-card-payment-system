from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Transaction
import requests
import json

@receiver(post_save, sender=Transaction)
def sync_with_fastapi(sender, instance, created, **kwargs):
    """Sync transaction with FastAPI payment service"""
    if created:
        # In production, you'd make an API call to FastAPI
        # For now, just log
        print(f"Transaction {instance.transaction_reference} created")