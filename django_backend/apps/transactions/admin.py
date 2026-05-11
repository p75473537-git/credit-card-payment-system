from django.contrib import admin
from django.http import HttpResponse
from .models import Transaction
import csv


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'user', 'amount', 'currency', 'status', 'created_at')
    list_filter = ('status', 'currency', 'created_at')
    search_fields = ('transaction_id', 'user__username', 'user__email')
    readonly_fields = ('transaction_id', 'created_at', 'updated_at', 'completed_at')

    fieldsets = (
        ('Transaction Info', {
            'fields': ('transaction_id', 'user', 'amount', 'currency', 'status')
        }),
        ('Payment Details', {
            'fields': ('description', 'card_last_four', 'card_type')
        }),
        ('Additional Info', {
            'fields': ('error_message', 'metadata', 'created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['export_selected_to_csv', 'mark_as_successful', 'mark_as_failed']

    def export_selected_to_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="selected_transactions.csv"'

        writer = csv.writer(response)
        writer.writerow(['Transaction ID', 'User', 'Amount', 'Status', 'Date'])

        for transaction in queryset:
            writer.writerow([
                transaction.transaction_id,
                transaction.user.username,
                f"{transaction.amount} {transaction.currency}",
                transaction.status,
                transaction.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])

        return response

    export_selected_to_csv.short_description = "Export selected transactions to CSV"

    def mark_as_successful(self, request, queryset):
        queryset.update(status='SUCCESS')
        self.message_user(request, f"{queryset.count()} transactions marked as successful.")

    mark_as_successful.short_description = "Mark selected as successful"

    def mark_as_failed(self, request, queryset):
        queryset.update(status='FAILED')
        self.message_user(request, f"{queryset.count()} transactions marked as failed.")

    mark_as_failed.short_description = "Mark selected as failed"