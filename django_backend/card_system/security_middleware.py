import re
import json
from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.core.cache import cache
import hashlib
import logging

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Add security headers to all responses"""

    def process_response(self, request, response):
        # Prevent XSS attacks
        response['X-XSS-Protection'] = '1; mode=block'

        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'

        # Clickjacking protection
        response['X-Frame-Options'] = 'DENY'

        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Content Security Policy
        response[
            'Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';"

        # HSTS (HTTP Strict Transport Security)
        if not request.is_secure():
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'

        return response


class SQLInjectionProtectionMiddleware(MiddlewareMixin):
    """Protect against SQL injection attacks"""

    SQL_PATTERNS = [
        r'\bSELECT\b.*\bFROM\b',
        r'\bINSERT\b.*\bINTO\b',
        r'\bUPDATE\b.*\bSET\b',
        r'\bDELETE\b.*\bFROM\b',
        r'\bDROP\b.*\bTABLE\b',
        r'\bALTER\b.*\bTABLE\b',
        r'\bUNION\b.*\bSELECT\b',
        r'--',
        r'/\*.*\*/',
        r'\bOR\b.*=',
        r'\bAND\b.*=',
        r'\bEXEC\b',
        r'\bXP_\w+\b'
    ]

    def process_request(self, request):
        # Check GET parameters
        for key, value in request.GET.items():
            if self._contains_sql_injection(str(value)):
                logger.warning(f"SQL injection attempt detected in GET: {value}")
                return JsonResponse({'error': 'Invalid request parameters'}, status=400)

        # Check POST parameters
        if request.method == 'POST':
            for key, value in request.POST.items():
                if self._contains_sql_injection(str(value)):
                    logger.warning(f"SQL injection attempt detected in POST: {value}")
                    return JsonResponse({'error': 'Invalid request data'}, status=400)

            # Check JSON body
            if request.body:
                try:
                    body = json.loads(request.body)
                    self._check_json_for_sql_injection(body)
                except:
                    pass

        return None

    def _contains_sql_injection(self, text):
        """Check if text contains SQL injection patterns"""
        text_upper = text.upper()
        for pattern in self.SQL_PATTERNS:
            if re.search(pattern, text_upper, re.IGNORECASE):
                return True
        return False

    def _check_json_for_sql_injection(self, obj):
        """Recursively check JSON object for SQL injection"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                self._check_json_for_sql_injection(value)
        elif isinstance(obj, list):
            for item in obj:
                self._check_json_for_sql_injection(item)
        elif isinstance(obj, str):
            if self._contains_sql_injection(obj):
                raise ValueError("SQL injection detected")


class RateLimitMiddleware(MiddlewareMixin):
    """Rate limiting to prevent brute force attacks"""

    def process_request(self, request):
        # Get client IP
        ip = self.get_client_ip(request)

        # Rate limit for login attempts
        if request.path == '/api/auth/login/':
            cache_key = f"login_attempts_{ip}"
            attempts = cache.get(cache_key, 0)

            if attempts >= 5:
                logger.warning(f"Rate limit exceeded for IP: {ip}")
                return JsonResponse({
                    'error': 'Too many login attempts. Please try again later.'
                }, status=429)

            cache.set(cache_key, attempts + 1, 300)  # 5 minutes

        # Rate limit for API calls
        cache_key_api = f"api_calls_{ip}"
        api_calls = cache.get(cache_key_api, 0)

        if api_calls >= 100:
            return JsonResponse({
                'error': 'API rate limit exceeded. Please slow down.'
            }, status=429)

        cache.set(cache_key_api, api_calls + 1, 60)  # 1 minute

        return None

    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class InputValidationMiddleware(MiddlewareMixin):
    """Validate and sanitize all inputs"""

    def process_request(self, request):
        # Sanitize GET parameters
        for key in request.GET.keys():
            original_value = request.GET[key]
            sanitized = self.sanitize_input(original_value)
            if original_value != sanitized:
                request.GET._mutable = True
                request.GET[key] = sanitized
                request.GET._mutable = False

        # Sanitize POST parameters
        if request.method == 'POST':
            for key in request.POST.keys():
                original_value = request.POST[key]
                sanitized = self.sanitize_input(original_value)
                if original_value != sanitized:
                    request.POST._mutable = True
                    request.POST[key] = sanitized
                    request.POST._mutable = False

        return None

    def sanitize_input(self, value):
        """Sanitize input to prevent XSS and injection"""
        if not isinstance(value, str):
            return value

        # Remove HTML tags
        value = re.sub(r'<[^>]*>', '', value)

        # Remove script tags
        value = re.sub(r'<script.*?>.*?</script>', '', value, flags=re.DOTALL)

        # Escape special characters
        value = value.replace('&', '&amp;')
        value = value.replace('<', '&lt;')
        value = value.replace('>', '&gt;')
        value = value.replace('"', '&quot;')
        value = value.replace("'", '&#x27;')

        # Remove null bytes
        value = value.replace('\x00', '')

        return value[:1000]  # Limit length