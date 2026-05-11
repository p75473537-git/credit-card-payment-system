from django.urls import path
from .views import (
    AdminDashboardView, UserManagementView, AdminCardManagementView,
    AdminTransactionManagementView, DailyPaymentSummaryView, AdminActivityLogView
)

urlpatterns = [
    path('dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('users/', UserManagementView.as_view(), name='admin-users'),
    path('users/<int:user_id>/', UserManagementView.as_view(), name='admin-user-detail'),
    path('cards/', AdminCardManagementView.as_view(), name='admin-cards'),
    path('cards/<int:card_id>/', AdminCardManagementView.as_view(), name='admin-card-delete'),
    path('transactions/', AdminTransactionManagementView.as_view(), name='admin-transactions'),
    path('daily-summary/', DailyPaymentSummaryView.as_view(), name='admin-daily-summary'),
    path('activity-logs/', AdminActivityLogView.as_view(), name='admin-activity-logs'),
]