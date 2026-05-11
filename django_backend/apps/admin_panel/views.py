from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAdminUser
from django.db.models import Count, Sum, Q, Avg, F
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.http import HttpResponse
from datetime import datetime, timedelta
import csv
import json
import logging
from decimal import Decimal

from .serializers import (
    UserAdminSerializer, CardAdminSerializer, TransactionAdminSerializer,
    AdminLogSerializer, DashboardStatsSerializer, DailyStatsSerializer
)
from apps.transactions.models import Transaction, AdminLog
from apps.cards.models import Card
from django.contrib.auth import get_user_model

User = get_user_model()
logger = logging.getLogger(__name__)


class AdminDashboardView(APIView):
    """Main admin dashboard with statistics"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        # Get date range filters
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)

        # User statistics
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        new_users = User.objects.filter(date_joined__gte=start_date).count()

        # Card statistics
        total_cards = Card.objects.count()
        active_cards = Card.objects.filter(is_active=True).count()
        cards_by_type = Card.objects.filter(is_active=True).values('card_type').annotate(
            count=Count('id')
        )

        # Transaction statistics
        transactions = Transaction.objects.filter(created_at__gte=start_date)
        total_transactions = transactions.count()
        successful_transactions = transactions.filter(status='SUCCESS').count()
        failed_transactions = transactions.filter(status='FAILED').count()
        pending_transactions = transactions.filter(status='PENDING').count()

        # Revenue statistics
        total_revenue = transactions.filter(status='SUCCESS').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')

        average_transaction = transactions.filter(status='SUCCESS').aggregate(
            avg=Avg('amount')
        )['avg'] or Decimal('0')

        success_rate = (successful_transactions / total_transactions * 100) if total_transactions > 0 else 0

        # Recent transactions
        recent_transactions = Transaction.objects.select_related('user', 'card').all()[:10]

        # Top users
        top_users = User.objects.annotate(
            total_spent=Sum('transactions__amount', filter=Q(transactions__status='SUCCESS'))
        ).order_by('-total_spent')[:5]

        # Recent activity logs
        recent_activity = AdminLog.objects.select_related('admin_user').all()[:10]

        return Response({
            'success': True,
            'data': {
                'users': {
                    'total': total_users,
                    'active': active_users,
                    'new': new_users,
                    'growth_rate': round((new_users / total_users * 100) if total_users > 0 else 0, 2)
                },
                'cards': {
                    'total': total_cards,
                    'active': active_cards,
                    'by_type': cards_by_type,
                    'active_rate': round((active_cards / total_cards * 100) if total_cards > 0 else 0, 2)
                },
                'transactions': {
                    'total': total_transactions,
                    'successful': successful_transactions,
                    'failed': failed_transactions,
                    'pending': pending_transactions,
                    'success_rate': round(success_rate, 2)
                },
                'revenue': {
                    'total': float(total_revenue),
                    'average': float(average_transaction),
                    'currency': 'USD'
                },
                'recent_transactions': TransactionAdminSerializer(recent_transactions, many=True).data,
                'top_users': [
                    {
                        'username': user.username,
                        'total_spent': float(user.total_spent) if user.total_spent else 0,
                        'email': user.email
                    }
                    for user in top_users if user.total_spent
                ],
                'recent_activity': AdminLogSerializer(recent_activity, many=True).data,
                'period_days': days
            }
        })


class UserManagementView(APIView):
    """Admin user management"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        """List all users with filters"""
        users = User.objects.all()

        # Apply filters
        search = request.query_params.get('search')
        is_active = request.query_params.get('is_active')
        is_staff = request.query_params.get('is_staff')

        if search:
            users = users.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(phone_number__icontains=search)
            )
        if is_active is not None:
            users = users.filter(is_active=is_active.lower() == 'true')
        if is_staff is not None:
            users = users.filter(is_staff=is_staff.lower() == 'true')

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        paginator = Paginator(users, page_size)
        current_page = paginator.get_page(page)

        serializer = UserAdminSerializer(current_page, many=True)

        # Log admin action
        self._log_action(request.user, 'VIEW', 'User', 0, {
            'filters': request.query_params.dict(),
            'total': paginator.count
        })

        return Response({
            'success': True,
            'data': {
                'users': serializer.data,
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count
                }
            }
        })

    def put(self, request, user_id):
        """Update user (activate/deactivate, change role)"""
        user = get_object_or_404(User, id=user_id)

        # Don't allow deactivating last admin
        if user.is_superuser and request.data.get('is_active') == False:
            admin_count = User.objects.filter(is_superuser=True, is_active=True).count()
            if admin_count <= 1:
                return Response({
                    'success': False,
                    'message': 'Cannot deactivate the only super admin'
                }, status=status.HTTP_400_BAD_REQUEST)

        # Update user fields
        if 'is_active' in request.data:
            user.is_active = request.data['is_active']
        if 'is_staff' in request.data:
            user.is_staff = request.data['is_staff']
        if 'phone_number' in request.data:
            user.phone_number = request.data['phone_number']

        user.save()

        # Log action
        self._log_action(request.user, 'EDIT', 'User', user.id, {
            'changes': request.data
        })

        return Response({
            'success': True,
            'message': 'User updated successfully',
            'data': UserAdminSerializer(user).data
        })

    def delete(self, request, user_id):
        """Delete user (soft delete)"""
        user = get_object_or_404(User, id=user_id)

        # Prevent deleting last admin
        if user.is_superuser:
            admin_count = User.objects.filter(is_superuser=True, is_active=True).count()
            if admin_count <= 1:
                return Response({
                    'success': False,
                    'message': 'Cannot delete the only super admin'
                }, status=status.HTTP_400_BAD_REQUEST)

        user.is_active = False
        user.save()

        self._log_action(request.user, 'DELETE', 'User', user.id, {
            'username': user.username
        })

        return Response({
            'success': True,
            'message': 'User deactivated successfully'
        })

    def _log_action(self, user, action, resource_type, resource_id, details=None):
        AdminLog.objects.create(
            admin_user=user,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=self.request.META.get('REMOTE_ADDR')
        )


class AdminCardManagementView(APIView):
    """Admin card management"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        """List all cards"""
        cards = Card.objects.select_related('user').all()

        # Apply filters
        search = request.query_params.get('search')
        card_type = request.query_params.get('card_type')
        is_active = request.query_params.get('is_active')

        if search:
            cards = cards.filter(
                Q(card_holder_name__icontains=search) |
                Q(last_four_digits=search) |
                Q(user__username__icontains=search) |
                Q(user__email__icontains=search)
            )
        if card_type:
            cards = cards.filter(card_type=card_type)
        if is_active is not None:
            cards = cards.filter(is_active=is_active.lower() == 'true')

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        paginator = Paginator(cards, page_size)
        current_page = paginator.get_page(page)

        serializer = CardAdminSerializer(current_page, many=True)

        self._log_action(request.user, 'VIEW', 'Card', 0, {'total': paginator.count})

        return Response({
            'success': True,
            'data': {
                'cards': serializer.data,
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count
                }
            }
        })

    def delete(self, request, card_id):
        """Delete card"""
        card = get_object_or_404(Card, id=card_id)
        card.is_active = False
        card.save()

        self._log_action(request.user, 'DELETE', 'Card', card.id, {
            'card_number': card.masked_card_number,
            'user': card.user.username
        })

        return Response({
            'success': True,
            'message': 'Card deleted successfully'
        })

    def _log_action(self, user, action, resource_type, resource_id, details=None):
        AdminLog.objects.create(
            admin_user=user,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=self.request.META.get('REMOTE_ADDR')
        )


class AdminTransactionManagementView(APIView):
    """Admin transaction management"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        """List all transactions with advanced filters"""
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

        serializer = TransactionAdminSerializer(current_page, many=True)

        # Get summary
        summary = transactions.aggregate(
            total_amount=Sum('amount'),
            total_count=Count('id'),
            success_count=Count('id', filter=Q(status='SUCCESS')),
            failed_count=Count('id', filter=Q(status='FAILED')),
            pending_count=Count('id', filter=Q(status='PENDING')),
            avg_amount=Avg('amount')
        )

        self._log_action(request.user, 'VIEW', 'Transaction', 0, {
            'filters': request.query_params.dict(),
            'total': paginator.count
        })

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
                    'successful': summary['success_count'],
                    'failed': summary['failed_count'],
                    'pending': summary['pending_count'],
                    'average_amount': float(summary['avg_amount'] or 0)
                }
            }
        })

    def _export_to_csv(self, transactions, admin_user):
        """Export transactions to CSV"""
        import csv
        from io import StringIO

        output = StringIO()
        writer = csv.writer(output)

        # Headers
        writer.writerow([
            'Transaction ID', 'Reference', 'User', 'Email', 'Amount', 'Currency',
            'Status', 'Description', 'Error', 'Processing Time (ms)', 'Created At', 'Completed At'
        ])

        for transaction in transactions:
            writer.writerow([
                transaction.id,
                transaction.transaction_reference,
                transaction.user.username,
                transaction.user.email,
                float(transaction.amount),
                transaction.currency,
                transaction.status,
                transaction.description,
                transaction.error_message,
                transaction.processing_time_ms or '',
                transaction.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                transaction.completed_at.strftime('%Y-%m-%d %H:%M:%S') if transaction.completed_at else ''
            ])

        AdminLog.objects.create(
            admin_user=admin_user,
            action='EXPORT',
            resource_type='Transaction',
            resource_id=0,
            details={'export_count': transactions.count()},
            ip_address=self.request.META.get('REMOTE_ADDR')
        )

        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response[
            'Content-Disposition'] = f'attachment; filename="transactions_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        return response

    def _log_action(self, user, action, resource_type, resource_id, details=None):
        AdminLog.objects.create(
            admin_user=user,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=self.request.META.get('REMOTE_ADDR')
        )


class DailyPaymentSummaryView(APIView):
    """Daily payment summary for admin"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        days = int(request.query_params.get('days', 7))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)

        # Daily aggregates
        daily_data = Transaction.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).values('created_at__date').annotate(
            total_transactions=Count('id'),
            total_amount=Sum('amount', filter=Q(status='SUCCESS')),
            successful=Count('id', filter=Q(status='SUCCESS')),
            failed=Count('id', filter=Q(status='FAILED')),
            unique_users=Count('user', distinct=True)
        ).order_by('created_at__date')

        # Prepare response
        result = []
        for item in daily_data:
            result.append({
                'date': item['created_at__date'],
                'transactions_count': item['total_transactions'],
                'total_amount': float(item['total_amount'] or 0),
                'successful_count': item['successful'],
                'failed_count': item['failed'],
                'unique_users': item['unique_users'],
                'success_rate': round(
                    (item['successful'] / item['total_transactions'] * 100) if item['total_transactions'] > 0 else 0, 2)
            })

        # Weekly summary
        weekly_total = sum(item['total_amount'] for item in result)
        weekly_transactions = sum(item['transactions_count'] for item in result)

        self._log_action(request.user, 'VIEW', 'Summary', 0, {'days': days})

        return Response({
            'success': True,
            'data': {
                'daily': result,
                'summary': {
                    'total_amount': float(weekly_total),
                    'total_transactions': weekly_transactions,
                    'average_daily': float(weekly_total / days) if days > 0 else 0,
                    'period_days': days
                }
            }
        })

    def _log_action(self, user, action, resource_type, resource_id, details=None):
        AdminLog.objects.create(
            admin_user=user,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=self.request.META.get('REMOTE_ADDR')
        )


class AdminActivityLogView(APIView):
    """View admin activity logs"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        logs = AdminLog.objects.select_related('admin_user').all()

        # Apply filters
        admin_id = request.query_params.get('admin_id')
        action = request.query_params.get('action')
        resource_type = request.query_params.get('resource_type')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        if admin_id:
            logs = logs.filter(admin_user_id=admin_id)
        if action:
            logs = logs.filter(action=action)
        if resource_type:
            logs = logs.filter(resource_type=resource_type)
        if start_date:
            logs = logs.filter(created_at__date__gte=start_date)
        if end_date:
            logs = logs.filter(created_at__date__lte=end_date)

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))

        paginator = Paginator(logs, page_size)
        current_page = paginator.get_page(page)

        serializer = AdminLogSerializer(current_page, many=True)

        return Response({
            'success': True,
            'data': {
                'logs': serializer.data,
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count
                }
            }
        })