# Audit app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from datetime import timedelta
from .models import AuditLog, BusinessEvent, DocumentRevision
from .serializers import (
    AuditLogSerializer, BusinessEventSerializer,
    DocumentRevisionSerializer, AuditLogFilterSerializer
)
from .services import AuditService
from apps.core.permissions import AuditFilterAccess, AuditReadOnly


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user').all()
    serializer_class = AuditLogSerializer
    permission_classes = [AuditReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['action', 'entity_type', 'user']
    search_fields = ['entity_repr', 'reason', 'source_document_ref']
    ordering = ['-timestamp']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        return self.queryset.filter(user=user)
    
    @action(detail=False, methods=['post'], permission_classes=[AuditFilterAccess])
    def filter_logs(self, request):
        """Advanced filtering for audit logs."""
        serializer = AuditLogFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        logs = self.get_queryset()
        
        if serializer.validated_data.get('user'):
            logs = logs.filter(user_id=serializer.validated_data['user'])
        if serializer.validated_data.get('action'):
            logs = logs.filter(action=serializer.validated_data['action'])
        if serializer.validated_data.get('entity_type'):
            logs = logs.filter(entity_type=serializer.validated_data['entity_type'])
        if serializer.validated_data.get('entity_id'):
            logs = logs.filter(entity_id=serializer.validated_data['entity_id'])
        if serializer.validated_data.get('from_date'):
            logs = logs.filter(timestamp__gte=serializer.validated_data['from_date'])
        if serializer.validated_data.get('to_date'):
            logs = logs.filter(timestamp__lte=serializer.validated_data['to_date'])
        
        limit = serializer.validated_data.get('limit', 100)
        logs = logs[:limit]
        
        return Response(AuditLogSerializer(logs, many=True).data)
    
    @action(detail=False, methods=['get'])
    def entity_history(self, request):
        """Get history for a specific entity."""
        entity_type = request.query_params.get('entity_type')
        entity_id = request.query_params.get('entity_id')
        
        if not entity_type or not entity_id:
            return Response(
                {'detail': 'entity_type and entity_id parameters required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        history = AuditService.get_entity_history(entity_type, int(entity_id))
        return Response(history)
    
    @action(detail=False, methods=['get'])
    def my_activity(self, request):
        """Get current user's activity."""
        from_date = request.query_params.get('from_date')
        to_date = request.query_params.get('to_date')
        
        history = AuditService.get_user_activity(request.user, from_date, to_date)
        return Response(history)


class BusinessEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BusinessEvent.objects.select_related('user').all()
    serializer_class = BusinessEventSerializer
    permission_classes = [AuditReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['event_type', 'severity']
    search_fields = ['title', 'description', 'entity_repr']
    ordering = ['-timestamp']
    
    @action(detail=False, methods=['get'])
    def timeline(self, request):
        """Get business event timeline."""
        from_date = request.query_params.get('from_date')
        to_date = request.query_params.get('to_date')
        event_types = request.query_params.getlist('event_types')
        severities = request.query_params.getlist('severities')
        limit = int(request.query_params.get('limit', 100))
        
        timeline = AuditService.get_business_timeline(
            from_date, to_date, event_types, severities, limit
        )
        return Response(timeline)
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get dashboard summary of business events."""
        # Last 7 days
        week_ago = timezone.now() - timedelta(days=7)
        events = self.get_queryset().filter(timestamp__gte=week_ago)
        
        summary = {
            'total_events': events.count(),
            'by_type': {},
            'by_severity': {},
            'recent_critical': [],
        }
        
        for event in events:
            summary['by_type'][event.get_event_type_display()] = \
                summary['by_type'].get(event.get_event_type_display(), 0) + 1
            summary['by_severity'][event.get_severity_display()] = \
                summary['by_severity'].get(event.get_severity_display(), 0) + 1
        
        # Recent critical events
        critical = events.filter(severity='CRITICAL')[:5]
        summary['recent_critical'] = BusinessEventSerializer(critical, many=True).data
        
        return Response(summary)


class DocumentRevisionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentRevision.objects.select_related('revised_by').all()
    serializer_class = DocumentRevisionSerializer
    permission_classes = [AuditReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['document_type']
    search_fields = ['document_repr', 'change_summary']
    ordering = ['-revised_at']
    
    @action(detail=False, methods=['get'])
    def document_history(self, request):
        """Get revision history for a specific document."""
        document_type = request.query_params.get('document_type')
        document_id = request.query_params.get('document_id')
        
        if not document_type or not document_id:
            return Response(
                {'detail': 'document_type and document_id parameters required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        revisions = self.get_queryset().filter(
            document_type=document_type,
            document_id=document_id
        )
        
        return Response(DocumentRevisionSerializer(revisions, many=True).data)