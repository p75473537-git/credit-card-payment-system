"""
COMPLETE DJANGO BACKEND - FIXED VERSION
Save this as django_server_fixed.py
"""

import os
import sys
from pathlib import Path
from datetime import timedelta, datetime
import uuid
import re
import random

# Use PyMySQL instead of mysqlclient on Windows
try:
    import pymysql

    pymysql.install_as_MySQLdb()
except ImportError:
    pass

# Django settings
BASE_DIR = Path(__file__).resolve().parent
SECRET_KEY = 'django-insecure-production-key-change-this-123456789'
DEBUG = True
ALLOWED_HOSTS = ['*']

# Database - using SQLite for simplicity (no MySQL needed)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Django setup
from django.conf import settings

settings.configure(
    DEBUG=DEBUG,
    SECRET_KEY=SECRET_KEY,
    ALLOWED_HOSTS=ALLOWED_HOSTS,
    INSTALLED_APPS=[
        'django.contrib.auth',
        'django.contrib.contenttypes',
        'django.contrib.sessions',
        'django.contrib.messages',
        'django.contrib.staticfiles',
        'rest_framework',
        'corsheaders',
    ],
    MIDDLEWARE=[
        'corsheaders.middleware.CorsMiddleware',
        'django.middleware.security.SecurityMiddleware',
        'django.contrib.sessions.middleware.SessionMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.middleware.csrf.CsrfViewMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
    ],
    ROOT_URLCONF=__name__,
    DATABASES=DATABASES,
    AUTH_USER_MODEL='auth.User',
    REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': (
            'rest_framework_simplejwt.authentication.JWTAuthentication',
        ),
        'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
    },
    SIMPLE_JWT={
        'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
        'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    },
    CORS_ALLOW_ALL_ORIGINS=True,
    CORS_ALLOW_CREDENTIALS=True,
    USE_TZ=True,
    TIME_ZONE='UTC',
    STATIC_URL='static/',
    DEFAULT_AUTO_FIELD='django.db.models.BigAutoField',
)

# Initialize Django
import django

django.setup()

# Now import Django components
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.auth import authenticate, get_user_model
from django.urls import path
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status, serializers
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import csv
from io import StringIO


# Custom User Manager
class UserManager(BaseUserManager):
    def create_user(self, email, name, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, username=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'ADMIN')
        return self.create_user(email, name, password, **extra_fields)


# Custom User Model
class User(AbstractUser):
    ROLE_CHOICES = [('USER', 'User'), ('ADMIN', 'Admin')]
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='USER')
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'username']

    def __str__(self):
        return f"{self.name} ({self.email})"


# Card Model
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


# Transaction Model
class Transaction(models.Model):
    STATUS_CHOICES = [('PENDING', 'Pending'), ('SUCCESS', 'Success'), ('FAILED', 'Failed')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    card = models.ForeignKey(Card, on_delete=models.SET_NULL, null=True, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    transaction_id = models.CharField(max_length=100, unique=True)
    response_data = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


# Create tables
try:
    with django.db.connection.schema_editor() as schema_editor:
        # Check if tables exist
        from django.db import connection

        tables = connection.introspection.table_names()
        if 'auth_user' not in tables:
            schema_editor.create_model(User)
        if 'cards_card' not in tables:
            schema_editor.create_model(Card)
        if 'transactions_transaction' not in tables:
            schema_editor.create_model(Transaction)
except Exception as e:
    print(f"Note: {e}")


# Serializers
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'name', 'role', 'created_at')


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    name = serializers.CharField()
    password = serializers.CharField(min_length=8)
    password_confirm = serializers.CharField(min_length=8)

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError("Email already exists")
        return data


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ('id', 'masked_card', 'last4', 'expiry_date', 'card_holder', 'created_at')


class TransactionSerializer(serializers.ModelSerializer):
    card_last4 = serializers.SerializerMethodField()

    def get_card_last4(self, obj):
        return obj.card.last4 if obj.card else 'N/A'

    class Meta:
        model = Transaction
        fields = ('id', 'transaction_id', 'amount', 'status', 'card_last4', 'created_at')


# Views
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = User.objects.create_user(
                username=serializer.validated_data['email'],
                email=serializer.validated_data['email'],
                name=serializer.validated_data['name'],
                password=serializer.validated_data['password']
            )
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = authenticate(username=serializer.validated_data['email'],
                                password=serializer.validated_data['password'])
            if user:
                refresh = RefreshToken.for_user(user)
                return Response({
                    'user': UserSerializer(user).data,
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class CardListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cards = Card.objects.filter(user=request.user, is_active=True)
        return Response(CardSerializer(cards, many=True).data)

    def post(self, request):
        card_number = request.data.get('card_number')
        expiry_date = request.data.get('expiry_date')
        card_holder = request.data.get('card_holder')
        cvv = request.data.get('cvv')  # Used only for validation, not stored

        # Validate
        cleaned = re.sub(r'\D', '', card_number)
        if len(cleaned) < 13:
            return Response({'error': 'Invalid card number'}, status=400)

        try:
            exp_date = datetime.strptime(expiry_date, '%m/%Y')
            if exp_date < datetime.now():
                return Response({'error': 'Card expired'}, status=400)
        except:
            return Response({'error': 'Invalid expiry date (MM/YYYY)'}, status=400)

        masked_card, last4 = Card.mask_card_number(card_number)
        card = Card.objects.create(
            user=request.user,
            masked_card=masked_card,
            last4=last4,
            expiry_date=expiry_date,
            card_holder=card_holder.upper()
        )
        return Response(CardSerializer(card).data, status=201)


class MakePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        card_id = request.data.get('card_id')
        amount = request.data.get('amount')
        cvv = request.data.get('cvv')

        try:
            card = Card.objects.get(id=card_id, user=request.user, is_active=True)
        except Card.DoesNotExist:
            return Response({'error': 'Card not found'}, status=404)

        transaction_id = str(uuid.uuid4())
        transaction = Transaction.objects.create(
            user=request.user,
            card=card,
            amount=amount,
            status='PENDING',
            transaction_id=transaction_id
        )

        # Simulate payment (80% success)
        import time
        time.sleep(1)  # Simulate processing

        if random.random() < 0.8:
            transaction.status = 'SUCCESS'
            transaction.response_data = {'message': 'Payment successful'}
            transaction.save()
            return Response({
                'transaction_id': transaction_id,
                'status': 'SUCCESS',
                'amount': amount,
                'message': 'Payment processed successfully'
            })
        else:
            transaction.status = 'FAILED'
            transaction.save()
            return Response({
                'transaction_id': transaction_id,
                'status': 'FAILED',
                'amount': amount,
                'message': 'Payment failed - insufficient funds'
            }, status=400)


class TransactionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')
        status_filter = request.GET.get('status')
        if status_filter:
            transactions = transactions.filter(status=status_filter)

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


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'ADMIN' and not request.user.is_superuser:
            return Response({'error': 'Admin access required'}, status=403)

        total_transactions = Transaction.objects.count()
        successful = Transaction.objects.filter(status='SUCCESS').count()
        failed = Transaction.objects.filter(status='FAILED').count()

        from django.db.models import Sum
        total_amount = Transaction.objects.filter(status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or 0

        recent = Transaction.objects.select_related('user').order_by('-created_at')[:10]
        recent_data = [{
            'transaction_id': t.transaction_id,
            'amount': float(t.amount),
            'status': t.status,
            'user_email': t.user.email,
            'created_at': t.created_at.isoformat() if t.created_at else None
        } for t in recent]

        return Response({
            'total_transactions': total_transactions,
            'successful_transactions': successful,
            'failed_transactions': failed,
            'success_rate': (successful / total_transactions * 100) if total_transactions > 0 else 0,
            'total_amount': float(total_amount),
            'recent_transactions': recent_data
        })


class ExportTransactionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'ADMIN' and not request.user.is_superuser:
            return Response({'error': 'Admin access required'}, status=403)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="transactions.csv"'

        writer = csv.writer(response)
        writer.writerow(['Transaction ID', 'User Email', 'Amount', 'Status', 'Date'])

        transactions = Transaction.objects.select_related('user').all().order_by('-created_at')
        for t in transactions:
            writer.writerow([t.transaction_id, t.user.email, float(t.amount), t.status, t.created_at])

        return response


# URLs
urlpatterns = [
    path('api/auth/register/', RegisterView.as_view(), name='register'),
    path('api/auth/login/', LoginView.as_view(), name='login'),
    path('api/auth/profile/', ProfileView.as_view(), name='profile'),
    path('api/cards/', CardListView.as_view(), name='cards'),
    path('api/transactions/pay/', MakePaymentView.as_view(), name='pay'),
    path('api/transactions/history/', TransactionHistoryView.as_view(), name='history'),
    path('api/admin/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('api/admin/export/', ExportTransactionsView.as_view(), name='admin-export'),
]

# WSGI application
from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()

# Run server
if __name__ == '__main__':
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)