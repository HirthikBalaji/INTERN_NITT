# Audit app serializers
from rest_framework import serializers
from .models import AuditLog, BusinessEvent, DocumentRevision
from apps.accounts.serializers import UserSerializer


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    entity_type_display = serializers.CharField(source='get_entity_type_display', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = '__all__'
        read_only_fields = ['id', 'timestamp']


class BusinessEventSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    
    class Meta:
        model = BusinessEvent
        fields = '__all__'
        read_only_fields = ['id', 'timestamp']


class DocumentRevisionSerializer(serializers.ModelSerializer):
    revised_by_name = serializers.CharField(source='revised_by.get_full_name', read_only=True)
    
    class Meta:
        model = DocumentRevision
        fields = '__all__'
        read_only_fields = ['id', 'revised_at']


class AuditLogFilterSerializer(serializers.Serializer):
    user = serializers.IntegerField(required=False)
    action = serializers.CharField(required=False)
    entity_type = serializers.CharField(required=False)
    entity_id = serializers.IntegerField(required=False)
    from_date = serializers.DateTimeField(required=False)
    to_date = serializers.DateTimeField(required=False)
    limit = serializers.IntegerField(default=100, max_value=1000)