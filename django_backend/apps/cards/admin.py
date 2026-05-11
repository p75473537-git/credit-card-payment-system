from django.contrib import admin
from .models import Card


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('user', 'card_type', 'masked_number', 'last_four', 'is_active', 'is_default', 'created_at')
    list_filter = ('card_type', 'is_active', 'is_default', 'created_at')
    search_fields = ('user__username', 'user__email', 'masked_number', 'last_four')
    readonly_fields = ('card_token', 'created_at', 'updated_at')

    fieldsets = (
        ('Card Information', {
            'fields': ('user', 'card_type', 'masked_number', 'last_four', 'card_token')
        }),
        ('Card Details', {
            'fields': ('expiry_month', 'expiry_year', 'cardholder_name')
        }),
        ('Status', {
            'fields': ('is_active', 'is_default')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )