from apps.transactions.models import AuditLog
from django.utils import timezone
import json
import logging

logger = logging.getLogger(__name__)


class AuditLogger:
    """Centralized audit logging"""

    @staticmethod
    def log_action(user_id, action, resource_type, resource_id, old_value=None, new_value=None, request=None):
        """Log user action for audit trail"""
        try:
            audit_log = AuditLog(
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                resource_id=str(resource_id),
                old_value=json.dumps(old_value) if old_value else None,
                new_value=json.dumps(new_value) if new_value else None,
                ip_address=request.META.get('REMOTE_ADDR') if request else None,
                user_agent=request.META.get('HTTP_USER_AGENT') if request else None,
                created_at=timezone.now()
            )
            audit_log.save()
            logger.info(f"Audit log created: {action} on {resource_type} by user {user_id}")
        except Exception as e:
            logger.error(f"Failed to create audit log: {str(e)}")

    @staticmethod
    def log_security_event(user_id, event_type, details, request=None):
        """Log security-related events"""
        AuditLogger.log_action(
            user_id=user_id,
            action=f"SECURITY_{event_type}",
            resource_type="security",
            resource_id=0,
            old_value=None,
            new_value=details,
            request=request
        )