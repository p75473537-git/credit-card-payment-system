from django.views.decorators.csrf import csrf_protect
from django.views.decorators.clickjacking import xframe_options_deny
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from functools import wraps
import logging

logger = logging.getLogger(__name__)


def require_https(view_func):
    """Decorator to enforce HTTPS"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.is_secure():
            logger.warning(f"Non-HTTPS request to {request.path}")
            return JsonResponse({
                'error': 'HTTPS required'
            }, status=403)
        return view_func(request, *args, **kwargs)

    return wrapper


def prevent_xss(view_func):
    """Decorator to add XSS protection headers"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        response['X-XSS-Protection'] = '1; mode=block'
        response['X-Content-Type-Options'] = 'nosniff'
        return response

    return wrapper


class SecurityHeaders:
    """Security headers for responses"""

    @staticmethod
    def add_security_headers(response):
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['X-Content-Type-Options'] = 'nosniff'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Content-Security-Policy'] = "default-src 'self'"
        return response


# Example usage with Django views
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated


class SecureAPIView(APIView):
    """Base secure API view with security headers"""
    permission_classes = [IsAuthenticated]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        return SecurityHeaders.add_security_headers(response)