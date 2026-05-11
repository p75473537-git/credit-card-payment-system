from django.urls import path
from .views import (
    TransactionHistoryView, TransactionDetailView, CreateTransactionView,
    UpdateTransactionStatusView, TransactionStatsView, AdminExportTransactionsView
)

urlpatterns = [
    path('history/', TransactionHistoryView.as_view(), name='transaction-history'),
    path('detail/<str:transaction_id>/', TransactionDetailView.as_view(), name='transaction-detail'),
    path('create/', CreateTransactionView.as_view(), name='create-transaction'),
    path('update-status/', UpdateTransactionStatusView.as_view(), name='update-status'),
    path('stats/', TransactionStatsView.as_view(), name='transaction-stats'),
    path('admin/export/', AdminExportTransactionsView.as_view(), name='admin-export'),
]