from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

# Import Swagger/API documentation (if installed)
try:
    from rest_framework import permissions
    from drf_yasg.views import get_schema_view
    from drf_yasg import openapi

    schema_view = get_schema_view(
        openapi.Info(
            title="Credit Card Payment System API",
            default_version='v1',
            description="API documentation for Credit Card Payment System",
            terms_of_service="https://www.google.com/policies/terms/",
            contact=openapi.Contact(email="contact@payment-system.local"),
            license=openapi.License(name="BSD License"),
        ),
        public=True,
        permission_classes=(permissions.AllowAny,),
    )

    swagger_urlpatterns = [
        path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
        path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
        path('swagger.json/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    ]
except ImportError:
    # If drf-yasg is not installed, provide empty patterns
    swagger_urlpatterns = []

# Main URL patterns
urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # JWT Authentication endpoints
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),

    # App URLs - Fixed to match your app structure
    path('api/auth/', include('authentication.urls')),  # Changed from 'apps.authentication'
    path('api/cards/', include('cards.urls')),  # Changed from 'apps.cards'
    path('api/transactions/', include('transactions.urls')),  # Changed from 'apps.transactions'
    path('api/admin/', include('admin_panel.urls')),  # Changed from 'apps.admin_panel'

    # Home page
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
]

# Add Swagger documentation URLs
urlpatterns += swagger_urlpatterns

# Static and Media files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

    # Debug toolbar (if installed)
    try:
        import debug_toolbar

        urlpatterns = [
                          path('__debug__/', include(debug_toolbar.urls)),
                      ] + urlpatterns
    except ImportError:
        pass

# Custom error handlers
handler400 = 'utils.views.bad_request'
handler403 = 'utils.views.permission_denied'
handler404 = 'utils.views.page_not_found'
handler500 = 'utils.views.server_error'