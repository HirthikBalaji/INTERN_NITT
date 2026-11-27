# Reports app serializers
from rest_framework import serializers
from .models import ReportDefinition, ReportExecution, ScheduledReport


class ReportDefinitionSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = ReportDefinition
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ReportExecutionSerializer(serializers.ModelSerializer):
    report_name = serializers.CharField(source='report_definition.name', read_only=True)
    executed_by_name = serializers.CharField(source='executed_by.get_full_name', read_only=True)
    
    class Meta:
        model = ReportExecution
        fields = '__all__'
        read_only_fields = ['id', 'started_at', 'completed_at', 'row_count', 'file_path', 'error_message']


class ScheduledReportSerializer(serializers.ModelSerializer):
    report_name = serializers.CharField(source='report_definition.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = ScheduledReport
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_run', 'next_run']


class ReportRequestSerializer(serializers.Serializer):
    """Serializer for report generation requests."""
    report_type = serializers.ChoiceField(choices=ReportDefinition.REPORT_TYPE_CHOICES)
    from_date = serializers.DateField(required=False)
    to_date = serializers.DateField(required=False)
    period = serializers.CharField(required=False)
    customer = serializers.IntegerField(required=False)
    product = serializers.IntegerField(required=False)
    supplier = serializers.IntegerField(required=False)
    location = serializers.IntegerField(required=False)
    export_format = serializers.ChoiceField(
        choices=['JSON', 'CSV', 'EXCEL', 'PDF'],
        default='JSON'
    )

    def validate(self, attrs):
        if attrs.get('from_date') and attrs.get('to_date') and attrs['from_date'] > attrs['to_date']:
            raise serializers.ValidationError({'to_date': 'to_date must be on or after from_date.'})
        return attrs