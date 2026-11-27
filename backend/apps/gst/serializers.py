# GST app serializers
from rest_framework import serializers
from .models import GSTRate, GSTReturn


class GSTRateSerializer(serializers.ModelSerializer):
    total_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = GSTRate
        fields = '__all__'
        read_only_fields = ['id']
    
    def get_total_rate(self, obj):
        return obj.cgst_rate + obj.sgst_rate + obj.igst_rate


class GSTReturnSerializer(serializers.ModelSerializer):
    filed_by_name = serializers.CharField(source='filed_by.get_full_name', read_only=True)
    
    class Meta:
        model = GSTReturn
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'filed_by', 'filed_at']


class GSTR1Serializer(serializers.Serializer):
    financial_year = serializers.CharField()
    period = serializers.CharField(required=False)
    b2b = serializers.ListField(child=serializers.DictField())
    b2c = serializers.ListField(child=serializers.DictField())
    export = serializers.ListField(child=serializers.DictField())
    summary = serializers.DictField()


class GSTR3BSerializer(serializers.Serializer):
    financial_year = serializers.CharField()
    period = serializers.CharField()
    outward = serializers.DictField()
    inward = serializers.DictField()
    itc_eligible = serializers.DictField()
    tax_payable = serializers.DictField()