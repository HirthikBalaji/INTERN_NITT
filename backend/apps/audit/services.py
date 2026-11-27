# Audit app services
from django.db import transaction
from django.utils import timezone
from apps.accounts.models import User
from .models import AuditLog, BusinessEvent, DocumentRevision
import json


class AuditService:
    """Core audit logging service."""
    
    @classmethod
    def log_action(cls, user: User, action: str, entity_type: str, entity_id: int,
                   entity_repr: str, previous_values: dict = None, new_values: dict = None,
                   changed_fields: list = None, source_document_type: str = '',
                   source_document_id: int = None, source_document_ref: str = '',
                   reason: str = '', request=None) -> AuditLog:
        """Log an audit action."""
        if previous_values is None:
            previous_values = {}
        if new_values is None:
            new_values = {}
        if changed_fields is None:
            changed_fields = []
        
        # Extract IP and user agent from request if provided
        ip_address = None
        user_agent = ''
        if request:
            ip_address = cls._get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
        
        audit_log = AuditLog.objects.create(
            user=user,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_repr=entity_repr,
            previous_values=previous_values,
            new_values=new_values,
            changed_fields=changed_fields,
            source_document_type=source_document_type,
            source_document_id=source_document_id,
            source_document_ref=source_document_ref,
            reason=reason,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        return audit_log
    
    @classmethod
    def log_business_event(cls, event_type: str, title: str, entity_type: str = '',
                           entity_id: int = None, entity_repr: str = '',
                           description: str = '', metadata: dict = None,
                           severity: str = 'INFO', user: User = None) -> BusinessEvent:
        """Log a business event."""
        if metadata is None:
            metadata = {}
        
        event = BusinessEvent.objects.create(
            event_type=event_type,
            severity=severity,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_repr=entity_repr,
            title=title,
            description=description,
            metadata=metadata,
            user=user,
        )
        
        return event
    
    @classmethod
    def log_document_revision(cls, document_type: str, document_id: int,
                              document_repr: str, snapshot: dict,
                              revised_by: User, change_summary: str = '') -> DocumentRevision:
        """Log a document revision."""
        # Get next revision number
        last_revision = DocumentRevision.objects.filter(
            document_type=document_type,
            document_id=document_id
        ).order_by('-revision_number').first()
        
        revision_number = (last_revision.revision_number + 1) if last_revision else 1
        
        revision = DocumentRevision.objects.create(
            document_type=document_type,
            document_id=document_id,
            document_repr=document_repr,
            revision_number=revision_number,
            revised_by=revised_by,
            snapshot=snapshot,
            change_summary=change_summary,
        )
        
        return revision
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @classmethod
    def get_entity_history(cls, entity_type: str, entity_id: int, limit: int = 100) -> list:
        """Get audit history for an entity."""
        logs = AuditLog.objects.filter(
            entity_type=entity_type,
            entity_id=entity_id
        ).select_related('user').order_by('-timestamp')[:limit]
        
        return [
            {
                'timestamp': log.timestamp,
                'user': log.user.get_full_name() or log.user.username,
                'action': log.get_action_display(),
                'entity_repr': log.entity_repr,
                'previous_values': log.previous_values,
                'new_values': log.new_values,
                'changed_fields': log.changed_fields,
                'source_document': log.source_document_ref,
                'reason': log.reason,
            }
            for log in logs
        ]
    
    @classmethod
    def get_user_activity(cls, user: User, from_date=None, to_date=None, limit: int = 100) -> list:
        """Get audit activity for a user."""
        logs = AuditLog.objects.filter(user=user).select_related('user').order_by('-timestamp')
        
        if from_date:
            logs = logs.filter(timestamp__gte=from_date)
        if to_date:
            logs = logs.filter(timestamp__lte=to_date)
        
        logs = logs[:limit]
        
        return [
            {
                'timestamp': log.timestamp,
                'action': log.get_action_display(),
                'entity_type': log.get_entity_type_display(),
                'entity_repr': log.entity_repr,
                'changed_fields': log.changed_fields,
                'source_document': log.source_document_ref,
                'reason': log.reason,
            }
            for log in logs
        ]
    
    @classmethod
    def get_business_timeline(cls, from_date=None, to_date=None, 
                              event_types=None, severities=None, limit: int = 100) -> list:
        """Get business event timeline."""
        events = BusinessEvent.objects.select_related('user').order_by('-timestamp')
        
        if from_date:
            events = events.filter(timestamp__gte=from_date)
        if to_date:
            events = events.filter(timestamp__lte=to_date)
        if event_types:
            events = events.filter(event_type__in=event_types)
        if severities:
            events = events.filter(severity__in=severities)
        
        events = events[:limit]
        
        return [
            {
                'timestamp': event.timestamp,
                'event_type': event.get_event_type_display(),
                'severity': event.get_severity_display(),
                'title': event.title,
                'description': event.description,
                'entity_repr': event.entity_repr,
                'user': event.user.get_full_name() if event.user else 'System',
                'metadata': event.metadata,
            }
            for event in events
        ]


# Middleware to automatically log API actions
class AuditMiddleware:
    """Middleware to automatically audit API requests."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        return response
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        # This can be extended to auto-log certain actions
        pass