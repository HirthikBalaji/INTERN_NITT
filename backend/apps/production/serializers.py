# Production app serializers
from rest_framework import serializers
from .models import (
    BillOfMaterials, BOMItem, ProductionRun,
    ProductionMaterialIssue, ProductionOutput, ProductionWaste
)
from apps.masters.serializers import (
    ProductVariantSerializer, RawMaterialSerializer,
    PackagingMaterialSerializer, UnitOfMeasurementSerializer
)
from apps.accounts.serializers import UserSerializer
from decimal import Decimal


class BOMItemSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    material_code = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    
    class Meta:
        model = BOMItem
        fields = '__all__'
        read_only_fields = ['id']
    
    def get_material_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        return obj.packaging_material.name if obj.packaging_material else 'N/A'
    
    def get_material_code(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.code if obj.raw_material else 'N/A'
        return obj.packaging_material.code if obj.packaging_material else 'N/A'


class BillOfMaterialsSerializer(serializers.ModelSerializer):
    items = BOMItemSerializer(many=True, read_only=True)
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    batch_unit_code = serializers.CharField(source='batch_unit.code', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    
    class Meta:
        model = BillOfMaterials
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class BOMCreateSerializer(serializers.ModelSerializer):
    items = BOMItemSerializer(many=True, write_only=True)
    
    class Meta:
        model = BillOfMaterials
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        bom = BillOfMaterials.objects.create(**validated_data)
        for item_data in items_data:
            BOMItem.objects.create(bom=bom, **item_data)
        return bom
    
    def update(self, instance, validated_data):
        items_data = validated_data.pop('items', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                BOMItem.objects.create(bom=instance, **item_data)
        
        return instance


class ProductionMaterialIssueSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    material_code = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    variance_quantity = serializers.SerializerMethodField()
    issued_by_name = serializers.CharField(source='issued_by.get_full_name', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    
    class Meta:
        model = ProductionMaterialIssue
        fields = '__all__'
        read_only_fields = ['id', 'issued_at', 'consumption_variance_percent', 
                           'consumption_variance_flagged', 'total_cost']
    
    def get_material_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        return obj.packaging_material.name if obj.packaging_material else 'N/A'
    
    def get_material_code(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.code if obj.raw_material else 'N/A'
        return obj.packaging_material.code if obj.packaging_material else 'N/A'
    
    def get_variance_quantity(self, obj):
        return obj.actual_quantity - obj.standard_quantity


class ProductionOutputSerializer(serializers.ModelSerializer):
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True)
    total_output = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductionOutput
        fields = '__all__'
        read_only_fields = ['id', 'recorded_at']
    
    def get_total_output(self, obj):
        return obj.good_quantity + obj.damaged_packaging_quantity + obj.waste_quantity


class ProductionWasteSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True)
    
    class Meta:
        model = ProductionWaste
        fields = '__all__'
        read_only_fields = ['id', 'recorded_at', 'total_cost']
    
    def get_material_name(self, obj):
        if obj.waste_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        elif obj.waste_type == 'PACKAGING':
            return obj.packaging_material.name if obj.packaging_material else 'N/A'
        elif obj.waste_type == 'FINISHED_GOOD':
            return obj.product_variant.name if obj.product_variant else 'N/A'
        return 'Process Loss'


class ProductionRunSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    bom_version = serializers.IntegerField(source='bom.version', read_only=True)
    material_issues = ProductionMaterialIssueSerializer(many=True, read_only=True)
    output_record = ProductionOutputSerializer(read_only=True)
    waste_records = ProductionWasteSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    supervisor_name = serializers.CharField(source='supervisor.get_full_name', read_only=True)
    expected_output = serializers.SerializerMethodField()
    actual_total_output = serializers.SerializerMethodField()
    yield_percent = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductionRun
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'yield_variance_percent',
                           'yield_variance_flagged', 'total_production_cost', 'cost_per_packet']
    
    def get_expected_output(self, obj):
        return obj.planned_quantity
    
    def get_actual_total_output(self, obj):
        return obj.good_output_quantity + obj.damaged_packaging_quantity + obj.waste_quantity
    
    def get_yield_percent(self, obj):
        if obj.planned_quantity > 0:
            return (obj.good_output_quantity / obj.planned_quantity) * 100
        return Decimal('0')


class ProductionRunCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating production runs."""
    
    class Meta:
        model = ProductionRun
        fields = [
            'product_variant', 'bom', 'planned_quantity', 'planned_date',
            'supervisor', 'labour_cost', 'power_gas_cost', 'other_overhead_cost'
        ]
    
    def validate(self, attrs):
        if attrs['planned_quantity'] <= 0:
            raise serializers.ValidationError({'planned_quantity': 'Must be positive.'})
        return attrs


class MaterialIssueCreateSerializer(serializers.Serializer):
    """Serializer for issuing materials."""
    material_issue_id = serializers.IntegerField()
    actual_quantity = serializers.DecimalField(max_digits=20, decimal_places=4)
    batch_id = serializers.IntegerField(required=False)


class OutputRecordSerializer(serializers.Serializer):
    """Serializer for recording production output."""
    good_quantity = serializers.DecimalField(max_digits=12, decimal_places=2)
    damaged_packaging_quantity = serializers.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    waste_quantity = serializers.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cartons_used = serializers.IntegerField(default=0)
    notes = serializers.CharField(required=False, allow_blank=True)


class VarianceReportSerializer(serializers.Serializer):
    """Serializer for variance reports."""
    production_run = serializers.CharField()
    product = serializers.CharField()
    planned_date = serializers.DateField()
    actual_start = serializers.DateTimeField(allow_null=True)
    actual_end = serializers.DateTimeField(allow_null=True)
    status = serializers.CharField()
    material_variances = serializers.ListField(child=serializers.DictField())
    yield_variance = serializers.DictField()
    costing = serializers.DictField()
    waste_records = serializers.ListField(child=serializers.DictField())