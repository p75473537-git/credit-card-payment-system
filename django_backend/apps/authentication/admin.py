from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'phone_number',  # Changed from 'phone' to match model field
        'is_staff',
        'is_admin',
        'is_active',
        'date_joined'
    )

    list_filter = (
        'is_staff',
        'is_active',
        'is_admin',
        'is_superuser',
        'is_email_verified',
        'is_2fa_enabled',
        'date_joined'
    )

    search_fields = (
        'username',
        'email',
        'phone_number',  # Changed from 'phone'
        'first_name',
        'last_name',
        'address'
    )

    ordering = ('-date_joined',)

    # Fields to display in the detail view
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal Info'), {'fields': (
            'first_name',
            'last_name',
            'email',
            'phone_number',  # Changed from 'phone'
            'address'
        )}),
        (_('Permissions'), {'fields': (
            'is_active',
            'is_staff',
            'is_superuser',
            'is_admin',
            'groups',
            'user_permissions'
        )}),
        (_('Security'), {'fields': (
            'last_login_ip',
            'last_login_device',
            'is_email_verified',
            'is_2fa_enabled',
            'failed_login_attempts',
            'locked_until'
        )}),
        (_('Important dates'), {'fields': (
            'last_login',
            'date_joined',
            'created_at',
            'updated_at'
        )}),
    )

    # Fields to display when adding a new user
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'email',
                'password1',
                'password2',
                'first_name',
                'last_name',
                'phone_number',
                'is_active',
                'is_staff',
                'is_admin'
            ),
        }),
    )

    readonly_fields = (
        'last_login',
        'date_joined',
        'created_at',
        'updated_at',
        'failed_login_attempts'
    )

    # Actions for bulk operations
    actions = ['make_active', 'make_inactive', 'make_admin', 'remove_admin']

    def make_active(self, request, queryset):
        """Bulk activate users"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} users were successfully activated.')

    make_active.short_description = 'Activate selected users'

    def make_inactive(self, request, queryset):
        """Bulk deactivate users"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} users were successfully deactivated.')

    make_inactive.short_description = 'Deactivate selected users'

    def make_admin(self, request, queryset):
        """Bulk make users admin"""
        updated = queryset.update(is_admin=True)
        self.message_user(request, f'{updated} users were successfully made admin.')

    make_admin.short_description = 'Make selected users admin'

    def remove_admin(self, request, queryset):
        """Bulk remove admin status"""
        updated = queryset.update(is_admin=False)
        self.message_user(request, f'{updated} users were successfully removed from admin.')

    remove_admin.short_description = 'Remove admin status from selected users'

    def get_queryset(self, request):
        """Optimize queryset with select_related if needed"""
        return super().get_queryset(request)

    def save_model(self, request, obj, form, change):
        """Handle saving the model"""
        if not change:  # New user
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


# Optional: Register a proxy model for better organization if needed
class ActiveUser(User):
    """Proxy model for active users only"""

    class Meta:
        proxy = True
        verbose_name = 'Active User'
        verbose_name_plural = 'Active Users'


@admin.register(ActiveUser)
class ActiveUserAdmin(CustomUserAdmin):
    """Admin for active users only"""

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_active=True)

    def has_add_permission(self, request):
        return False  # Disable adding through this proxy


class AdminUser(User):
    """Proxy model for admin users only"""

    class Meta:
        proxy = True
        verbose_name = 'Admin User'
        verbose_name_plural = 'Admin Users'


@admin.register(AdminUser)
class AdminUserAdmin(CustomUserAdmin):
    """Admin for admin users only"""

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_admin=True)