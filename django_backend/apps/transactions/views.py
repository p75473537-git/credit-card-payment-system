from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db.models import Q, Sum, Count, Avg
from django.utils import timezone
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
import csv
from datetime import datetime, timedelta
from io import StringIO
import logging
import requests
from django.conf import settings

from .models import Transaction, AdminLog
from .serializers import TransactionSerializer, AdminLogSerializer

logger = logging.getLogger(__name__)


class TransactionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get transaction history for logged-in user with advanced filters"""
        transactions = Transaction.objects.filter(user=request.user)

        # Apply filters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        min_amount = request.query_params.get('min_amount')
        max_amount = request.query_params.get('max_amount')
        status = request.query_params.get('status')
        search = request.query_params.get('search')

        if start_date:
            transactions = transactions.filter(created_at__date__gte=start_date)
        if end_date:
            transactions = transactions.filter(created_at__date__lte=end_date)
        if min_amount:
            transactions = transactions.filter(amount__gte=min_amount)
        if max_amount:
            transactions = transactions.filter(amount__lte=max_amount)
        if status:
            transactions = transactions.filter(status=status)
        if search:
            transactions = transactions.filter(
                Q(transaction_reference__icontains=search) |
                Q(description__icontains=search)
            )

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        paginator = Paginator(transactions, page_size)
        current_page = paginator.get_page(page)

        serializer = TransactionSerializer(current_page, many=True)

        # Get statistics
        stats = transactions.aggregate(
            total_amount=Sum('amount'),
            average_amount=Avg('amount'),
            total_count=Count('id'),
            success_count=Count('id', filter=Q(status='SUCCESS')),
            failed_count=Count('id', filter=Q(status='FAILED'))
        )

        return Response({
            'success': True,
            'data': {
                'transactions': serializer.data,
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count,
                    'has_next': current_page.has_next(),
                    'has_previous': current_page.has_previous()
                },
                'statistics': {
                    'total_amount': float(stats['total_amount'] or 0),
                    'average_amount': float(stats['average_amount'] or 0),
                    'total_transactions': stats['total_count'],
                    'success_rate': round(
                        (stats['success_count'] / stats['total_count'] * 100) if stats['total_count'] > 0 else 0, 2),
                    'success_count': stats['success_count'],
                    'failed_count': stats['failed_count']
                }
            }
        })


class TransactionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, transaction_id):
        """Get single transaction details with full info"""
        transaction = get_object_or_404(Transaction, transaction_id=transaction_id)

        # Check authorization
        if transaction.user != request.user and not request.user.is_staff:
            return Response({
                'success': False,
                'message': 'You do not have permission to view this transaction'
            }, status=status.HTTP_403_FORBIDDEN)

        # If user is admin, log the view
        if request.user.is_staff:
            self._log_admin_action(request.user, 'VIEW', 'Transaction', transaction.id,
                                   {'transaction_reference': transaction.transaction_reference})

        serializer = TransactionSerializer(transaction)

        # Get additional info from FastAPI if available
        fastapi_data = None
        if transaction.fastapi_transaction_id:
            try:
                response = requests.get(
                    f"{settings.FASTAPI_URL}/api/payments/status/{transaction.fastapi_transaction_id}",
                    timeout=5
                )
                if response.status_code == 200:
                    fastapi_data = response.json()
            except:
                pass

        return Response({
            'success': True,
            'data': serializer.data,
            'fastapi_data': fastapi_data
        })


class ProcessPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Initiate payment through FastAPI"""
        from .serializers import ProcessPaymentSerializer

        serializer = ProcessPaymentSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                # Create local transaction record
                transaction = Transaction.objects.create(
                    user=request.user,
                    card_id=serializer.validated_data['card_id'],
                    amount=serializer.validated_data['amount'],
                    currency=serializer.validated_data.get('currency', 'USD'),
                    description=serializer.validated_data.get('description', ''),
                    status='PROCESSING'
                )

                # Call FastAPI payment service
                payment_data = {
                    'user_id': request.user.id,
                    'card_id': serializer.validated_data['card_id'],
                    'amount': float(serializer.validated_data['amount']),
                    'currency': serializer.validated_data.get('currency', 'USD'),
                    'description': serializer.validated_data.get('description', ''),
                    'cvv': serializer.validated_data['cvv']
                }

                response = requests.post(
                    f"{settings.FASTAPI_URL}/api/payments/process",
                    json=payment_data,
                    timeout=30
                )

                if response.status_code == 202:
                    payment_response = response.json()
                    transaction.fastapi_transaction_id = payment_response.get('transaction_id')
                    transaction.transaction_reference = payment_response.get('transaction_reference')
                    transaction.save()

                    return Response({
                        'success': True,
                        'message': 'Payment is being processed',
                        'data': {
                            'transaction_id': transaction.transaction_id,
                            'transaction_reference': transaction.transaction_reference,
                            'status': transaction.status,
                            'amount': transaction.amount
                        }
                    }, status=status.HTTP_202_ACCEPTED)
                else:
                    transaction.status = 'FAILED'
                    transaction.error_message = 'Payment gateway error'
                    transaction.save()
                    return Response({
                        'success': False,
                        'message': 'Payment processing failed'
                    }, status=status.HTTP_400_BAD_REQUEST)

            except Exception as e:
                logger.error(f"Payment processing error: {str(e)}")
                return Response({
                    'success': False,
                    'message': 'Payment processing error',
                    'error': str(e)
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            'success': False,
            'message': 'Validation failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class AdminTransactionView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        """Admin view all transactions with filters and export"""

        transactions = Transaction.objects.select_related('user', 'card').all()

        # Apply filters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        min_amount = request.query_params.get('min_amount')
        max_amount = request.query_params.get('max_amount')
        status = request.query_params.get('status')
        user_id = request.query_params.get('user_id')
        search = request.query_params.get('search')

        if start_date:
            transactions = transactions.filter(created_at__date__gte=start_date)
        if end_date:
            transactions = transactions.filter(created_at__date__lte=end_date)
        if min_amount:
            transactions = transactions.filter(amount__gte=min_amount)
        if max_amount:
            transactions = transactions.filter(amount__lte=max_amount)
        if status:
            transactions = transactions.filter(status=status)
        if user_id:
            transactions = transactions.filter(user_id=user_id)
        if search:
            transactions = transactions.filter(
                Q(transaction_reference__icontains=search) |
                Q(user__username__icontains=search) |
                Q(user__email__icontains=search)
            )

        # Check if export requested
        export_csv = request.query_params.get('export_csv', 'false').lower() == 'true'
        if export_csv:
            return self._export_to_csv(transactions, request.user)

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))

        paginator = Paginator(transactions, page_size)
        current_page = paginator.get_page(page)

        serializer = TransactionSerializer(current_page, many=True)

        # Get summary statistics
        summary = transactions.aggregate(
            total_amount=Sum('amount'),
            total_count=Count('id'),
            success_count=Count('id', filter=Q(status='SUCCESS')),
            failed_count=Count('id', filter=Q(status='FAILED')),
            pending_count=Count('id', filter=Q(status='PENDING')),
            total_processing_time=Avg('processing_time_ms')
        )

        # Log admin view
        self._log_admin_action(request.user, 'VIEW', 'Transaction', 0,
                               {'filters': request.query_params.dict(), 'total_count': paginator.count})

        return Response({
            'success': True,
            'data': {
                'transactions': serializer.data,
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count
                },
                'summary': {
                    'total_amount': float(summary['total_amount'] or 0),
                    'total_transactions': summary['total_count'],
                    'successful_transactions': summary['success_count'],
                    'failed_transactions': summary['failed_count'],
                    'pending_transactions': summary['pending_count'],
                    'average_processing_time_ms': summary['total_processing_time']
                }
            }
        })

    def _export_to_csv(self, transactions, admin_user):
        """Export filtered transactions to CSV"""
        output = StringIO()
        writer = csv.writer(output)

        # Write headers
        writer.writerow([
            'Transaction ID', 'Reference', 'User ID', 'Username', 'User Email',
            'Amount', 'Currency', 'Status', 'Description', 'Error Message',
            'Processing Time (ms)', 'Created At', 'Completed At', 'Card Last 4'
        ])

        # Write data
        for transaction in transactions:
            writer.writerow([
                transaction.transaction_id,
                transaction.transaction_reference,
                transaction.user.id,
                transaction.user.username,
                transaction.user.email,
                float(transaction.amount),
                transaction.currency,
                transaction.status,
                transaction.description,
                transaction.error_message,
                transaction.processing_time_ms or '',
                transaction.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                transaction.completed_at.strftime('%Y-%m-%d %H:%M:%S') if transaction.completed_at else '',
                transaction.card.last_four_digits if transaction.card else ''
            ])

        # Log export action
        self._log_admin_action(admin_user, 'EXPORT', 'Transaction', 0,
                               {'export_count': transactions.count()})

        # Prepare response
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response[
            'Content-Disposition'] = f'attachment; filename="transactions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        return response

    def _log_admin_action(self, user, action, resource_type, resource_id, details=None):
        """Log admin action"""
        AdminLog.objects.create(
            admin_user=user,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {}
        )


# Add this serializer to transactions/serializers.py
class ProcessPaymentSerializer(serializers.Serializer):
    card_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    currency = serializers.CharField(max_length=3, default='USD')
    cvv = serializers.CharField(max_length=4, min_length=3)
    description = serializers.CharField(required=False, allow_blank=True)

    def validate_card_id(self, value):
        from apps.cards.models import Card
        try:
            card = Card.objects.get(id=value, user=self.context['request'].user, is_active=True)
            return value
        except Card.DoesNotExist:
            raise serializers.ValidationError("Invalid or inactive card")