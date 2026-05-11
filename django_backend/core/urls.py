from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('users.urls')),
    path('api/cards/', include('cards.urls')),
    path('api/transactions/', include('transactions.urls')),
    path('api/admin-panel/', include('admin_panel.urls')),
]