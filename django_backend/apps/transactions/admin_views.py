from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import Transaction


@staff_member_required
def daily_payment_summary(request):
    # Get last 30 days data
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    daily_data = []
    for i in range(30):
        day_start = end_date - timedelta(days=i)
        day_end = day_start + timedelta(days=1)

        transactions = Transaction.objects.filter(
            created_at__gte=day_start,
            created_at__lt=day_end
        )

        daily_data.append({
            'date': day_start.strftime('%Y-%m-%d'),
            'day_name': day_start.strftime('%A'),
            'total_transactions': transactions.count(),
            'successful': transactions.filter(status='SUCCESS').count(),
            'failed': transactions.filter(status='FAILED').count(),
            'pending': transactions.filter(status='PENDING').count(),
            'total_amount': transactions.filter(status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or 0,
            'avg_amount': transactions.filter(status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or 0 / max(
                transactions.filter(status='SUCCESS').count(), 1)
        })

    # Get summary statistics
    total_stats = Transaction.objects.filter(created_at__gte=start_date).aggregate(
        total=Sum('amount'),
        count=Count('id'),
        successful_count=Count('id', filter=Q(status='SUCCESS')),
        failed_count=Count('id', filter=Q(status='FAILED')),
        total_successful=Sum('amount', filter=Q(status='SUCCESS'))
    )

    context = {
        'daily_data': daily_data,
        'total_stats': total_stats,
        'title': 'Daily Payment Summary',
        'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
    }
    return render(request, 'admin/transactions/daily_summary.html', context)