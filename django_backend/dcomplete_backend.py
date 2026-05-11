#!/usr/bin/env python
"""
COMPLETE DJANGO BACKEND FOR CREDIT CARD PAYMENT SYSTEM
This is a consolidated single file containing all Django code.
To deploy: Extract to proper Django project structure or use as is with proper setup.
"""

import os
import sys
from pathlib import Path
from datetime import timedelta, datetime
import uuid
import re
import random
import requests
import csv
from io import StringIO
from decimal import Decimal

# Django settings
BASE_DIR = Path(__file__).resolve().parent
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-production-key-change-this-123456789')
DEBUG = os.environ.get('DEBUG', 'False') == 'True'
ALLOWED_HOSTS = ['*']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'django_filters',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'complete_backend'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
        ],
    },
}]

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'payment_system'),
        'USER': os.environ.get('DB_USER', 'root'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'password'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'OPTIONS': {'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"},
    }
}

# Auth
AUTH_USER_MODEL = 'User'
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ('rest_framework_simplejwt.authentication.JWTAuthentication',),
    'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.IsAuthenticated',),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
}

CORS_ALLOW_ALL_ORIGINS = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

FASTAPI_URL = os.environ.get('FASTAPI_URL', 'http://localhost:8001')

# ============= MODELS =============

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import MinValueValidator, MaxValueValidator


class UserManager(BaseUserManager):
    def create_user(self, email, name, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'ADMIN')
        return self.create_user(email, name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [('USER', 'User'), ('ADMIN', 'Admin')]

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='USER')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return f"{self.name} ({self.email})"


class Card(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cards')
    masked_card = models.CharField(max_length=19)
    last4 = models.CharField(max_length=4)
    expiry_date = models.CharField(max_length=7)
    card_holder = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def mask_card_number(card_number):
        cleaned = re.sub(r'\D', '', card_number)
        last4 = cleaned[-4:]
        masked = f"**** **** **** {last4}"
        return masked, last4


class Transaction(models.Model):
    STATUS_CHOICES = [('PENDING', 'Pending'), ('SUCCESS', 'Success'), ('FAILED', 'Failed')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    card = models.ForeignKey(Card, on_delete=models.SET_NULL, null=True, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    transaction_id = models.CharField(max_length=100, unique=True)
    response_data = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


# ============= SERIALIZERS =============

from rest_framework import serializers
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'name', 'role', 'created_at')
        read_only_fields = ('id', 'created_at')


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('email', 'name', 'password', 'password_confirm')

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({"password": "Passwords don't match"})
        return data

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(email=data['email'], password=data['password'])
        if not user:
            raise serializers.ValidationError("Invalid credentials")
        if not user.is_active:
            raise serializers.ValidationError("Account disabled")
        data['user'] = user
        return data


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ('id', 'masked_card', 'last4', 'expiry_date', 'card_holder', 'is_active', 'created_at')
        read_only_fields = ('id', 'masked_card', 'last4', 'created_at')


class AddCardSerializer(serializers.Serializer):
    card_number = serializers.CharField(min_length=13, max_length=19)
    expiry_date = serializers.CharField(min_length=7, max_length=7)
    card_holder = serializers.CharField(max_length=255)
    cvv = serializers.CharField(min_length=3, max_length=4)

    def validate_card_number(self, value):
        cleaned = re.sub(r'\D', '', value)
        if len(cleaned) < 13 or len(cleaned) > 19:
            raise serializers.ValidationError("Invalid card number length")
        return cleaned

    def validate_expiry_date(self, value):
        try:
            exp_date = datetime.strptime(value, '%m/%Y')
            if exp_date < datetime.now():
                raise serializers.ValidationError("Card has expired")
        except ValueError:
            raise serializers.ValidationError("Invalid expiry date format. Use MM/YYYY")
        return value


class TransactionSerializer(serializers.ModelSerializer):
    card_last4 = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = ('id', 'transaction_id', 'amount', 'status', 'card_last4', 'user_email', 'created_at')

    def get_card_last4(self, obj):
        return obj.card.last4 if obj.card else 'N/A'

    def get_user_email(self, obj):
        return obj.user.email


class PaymentRequestSerializer(serializers.Serializer):
    card_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)
    cvv = serializers.CharField(min_length=3, max_length=4)


# ============= VIEWS =============

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from django.http import HttpResponse
from django.db.models import Sum, Count, Q
from django.utils.timezone import now
from django.core.paginator import Paginator
import functools


# Rate limiting decorator
class RateLimit:
    def __init__(self, rate=5, window=3600):
        self.rate = rate
        self.window = window
        self.requests = {}

    def __call__(self, func):
        @functools.wraps(func)
        def wrapper(view_instance, request, *args, **kwargs):
            ip = request.META.get('REMOTE_ADDR', 'unknown')
            now_time = time.time()

            if ip not in self.requests:
                self.requests[ip] = []

            self.requests[ip] = [t for t in self.requests[ip] if now_time - t < self.window]

            if len(self.requests[ip]) >= self.rate:
                return Response({'error': 'Rate limit exceeded'}, status=status.HTTP_429_TOO_MANY_REQUESTS)

            self.requests[ip].append(now_time)
            return func(view_instance, request, *args, **kwargs)

        return wrapper


import time


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    @RateLimit(rate=5, window=3600)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            })
        return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logged out successfully'})
        except Exception:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)


class ProfileView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class CardListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cards = Card.objects.filter(user=request.user, is_active=True)
        return Response(CardSerializer(cards, many=True).data)

    def post(self, request):
        serializer = AddCardSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        masked_card, last4 = Card.mask_card_number(data['card_number'])

        card = Card.objects.create(
            user=request.user,
            masked_card=masked_card,
            last4=last4,
            expiry_date=data['expiry_date'],
            card_holder=data['card_holder']
        )

        return Response(CardSerializer(card).data, status=status.HTTP_201_CREATED)


class CardDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, card_id):
        try:
            card = Card.objects.get(id=card_id, user=request.user, is_active=True)
            card.is_active = False
            card.save()
            return Response({'message': 'Card deleted successfully'})
        except Card.DoesNotExist:
            return Response({'error': 'Card not found'}, status=status.HTTP_404_NOT_FOUND)


class TransactionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')

        # Apply filters
        status_filter = request.GET.get('status')
        if status_filter:
            transactions = transactions.filter(status=status_filter)

        start_date = request.GET.get('start_date')
        if start_date:
            transactions = transactions.filter(created_at__gte=start_date)

        end_date = request.GET.get('end_date')
        if end_date:
            transactions = transactions.filter(created_at__lte=end_date)

        min_amount = request.GET.get('min_amount')
        if min_amount:
            transactions = transactions.filter(amount__gte=min_amount)

        max_amount = request.GET.get('max_amount')
        if max_amount:
            transactions = transactions.filter(amount__lte=max_amount)

        # Pagination
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))
        paginator = Paginator(transactions, page_size)

        if page > paginator.num_pages:
            return Response({'results': [], 'total': 0, 'page': page, 'total_pages': 0})

        serializer = TransactionSerializer(paginator.page(page), many=True)
        return Response({
            'results': serializer.data,
            'total': paginator.count,
            'page': page,
            'total_pages': paginator.num_pages
        })


class MakePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PaymentRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        try:
            card = Card.objects.get(id=data['card_id'], user=request.user, is_active=True)
        except Card.DoesNotExist:
            return Response({'error': 'Card not found'}, status=status.HTTP_404_NOT_FOUND)

        transaction_id = str(uuid.uuid4())

        transaction = Transaction.objects.create(
            user=request.user,
            card=card,
            amount=data['amount'],
            status='PENDING',
            transaction_id=transaction_id
        )

        try:
            payment_data = {
                'transaction_id': transaction_id,
                'card_last4': card.last4,
                'amount': str(data['amount']),
                'cvv': data['cvv']
            }

            response = requests.post(f"{FASTAPI_URL}/process-payment", json=payment_data, timeout=10)

            if response.status_code == 200:
                result = response.json()
                transaction.status = result['status']
                transaction.response_data = result
                transaction.save()

                return Response({
                    'transaction_id': transaction.transaction_id,
                    'status': transaction.status,
                    'amount': transaction.amount,
                    'message': result.get('message', 'Payment processed')
                })
            else:
                transaction.status = 'FAILED'
                transaction.save()
                return Response({'error': 'Payment processing failed'}, status=status.HTTP_502_BAD_GATEWAY)

        except requests.RequestException:
            transaction.status = 'FAILED'
            transaction.save()
            return Response({'error': 'Payment service unavailable'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class IsAdminPermission(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == 'ADMIN'


class AdminDashboardView(APIView):
    permission_classes = [IsAdminPermission]

    def get(self, request):
        today = now().date()
        today_start = datetime.combine(today, datetime.min.time())

        total_transactions = Transaction.objects.count()
        successful = Transaction.objects.filter(status='SUCCESS').count()
        failed = Transaction.objects.filter(status='FAILED').count()
        total_amount = Transaction.objects.filter(status='SUCCESS').aggregate(total=Sum('amount'))['total'] or 0

        today_transactions = Transaction.objects.filter(created_at__date=today)
        today_amount = today_transactions.filter(status='SUCCESS').aggregate(total=Sum('amount'))['total'] or 0

        recent = Transaction.objects.select_related('user', 'card').order_by('-created_at')[:10]
        recent_data = [{
            'transaction_id': t.transaction_id,
            'amount': float(t.amount),
            'status': t.status,
            'user_email': t.user.email,
            'created_at': t.created_at
        } for t in recent]

        return Response({
            'total_transactions': total_transactions,
            'successful_transactions': successful,
            'failed_transactions': failed,
            'success_rate': (successful / total_transactions * 100) if total_transactions > 0 else 0,
            'total_amount': float(total_amount),
            'today_transactions': today_transactions.count(),
            'today_amount': float(today_amount),
            'recent_transactions': recent_data
        })


class ExportTransactionsView(APIView):
    permission_classes = [IsAdminPermission]

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="transactions.csv"'

        writer = csv.writer(response)
        writer.writerow(['Transaction ID', 'User Email', 'Amount', 'Status', 'Card Last4', 'Created At'])

        transactions = Transaction.objects.select_related('user', 'card').all().order_by('-created_at')
        for t in transactions:
            writer.writerow([
                t.transaction_id, t.user.email, float(t.amount),
                t.status, t.card.last4 if t.card else 'N/A', t.created_at
            ])

        return response


# ============= URLS =============

from django.urls import path

urlpatterns = [
    path('api/auth/register/', RegisterView.as_view(), name='register'),
    path('api/auth/login/', LoginView.as_view(), name='login'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/auth/profile/', ProfileView.as_view(), name='profile'),
    path('api/cards/', CardListView.as_view(), name='cards'),
    path('api/cards/<int:card_id>/', CardDetailView.as_view(), name='card-detail'),
    path('api/transactions/history/', TransactionHistoryView.as_view(), name='transaction-history'),
    path('api/transactions/pay/', MakePaymentView.as_view(), name='make-payment'),
    path('api/admin/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('api/admin/export/', ExportTransactionsView.as_view(), name='admin-export'),
]

# ============= WSGI =============

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()

# ============= MANAGEMENT COMMANDS =============

import django

django.setup()


def main():
    """Run the Django development server"""
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()