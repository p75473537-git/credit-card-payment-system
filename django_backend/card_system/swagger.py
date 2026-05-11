from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions
from django.urls import path, re_path

schema_view = get_schema_view(
    openapi.Info(
        title="Credit Card Payment System API",
        default_version='v1',
        description="""
        # Credit Card Payment System API Documentation

        ## Overview
        This is a comprehensive payment processing system that handles:
        - User authentication with JWT
        - Secure card management
        - Payment processing
        - Transaction management
        - Admin analytics

        ## Authentication
        Most endpoints require JWT token authentication. 
        Obtain token via `/api/auth/login/` endpoint.

        ## Security Features
        - Passwords encrypted with bcrypt
        - No CVV storage
        - Card numbers masked
        - SQL injection protection
        - Rate limiting enabled

        ## Rate Limits
        - Login: 5 attempts per 5 minutes
        - API: 100 requests per minute

        ## Error Codes
        - 200: Success
        - 201: Created
        - 400: Bad Request
        - 401: Unauthorized
        - 403: Forbidden
        - 404: Not Found
        - 429: Too Many Requests
        - 500: Internal Server Error
        """,
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="support@creditcard.com"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]