from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from apps.transactions.admin_views import daily_payment_summary

schema_view = get_schema_view(
    openapi.Info(
        title="Payment System API",
        default_version='v1',
        description="API documentation for Payment System",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@paymentsystem.local"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    path('admin/daily-summary/', daily_payment_summary, name='daily-summary'),

    # API endpoints
    path('api/auth/', include('apps.authentication.urls')),
    path('api/cards/', include('apps.cards.urls')),
    path('api/transactions/', include('apps.transactions.urls')),

    # API Documentation
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)