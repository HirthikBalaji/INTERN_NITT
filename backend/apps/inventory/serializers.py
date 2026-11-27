# Inventory app serializers
from rest_framework import serializers
from .models import (
    StockLocation, InventoryItem, StockMovement, Batch,
    StockAdjustment, StockAdjustmentLine
)
from apps.masters.serializers import UnitOfMeasurementSerializer
from apps.masters.models import UnitOfMeasurement
from apps.accounts.serializers import UserSerializer
from decimal import Decimal


class StockLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockLocation
        fields = '__all__'
        read_only_fields = ['id']


class BatchSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(source='raw_material.name', read_only=True)
    packaging_material_name = serializers.CharField(source='packaging_material.name', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    
    class Meta:
        model = Batch
        fields = '__all__'
        read_only_fields = ['id', 'created_at']


class InventoryItemSerializer(serializers.ModelSerializer):
    item_name = serializers.SerializerMethodField()
    unit_code = serializers.SerializerMethodField()
    location_code = serializers.CharField(source='location.code', read_only=True)
    location_name = serializers.CharField(source='location.name', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    
    class Meta:
        model = InventoryItem
        fields = '__all__'
        read_only_fields = ['id', 'updated_at', 'last_movement_date']
    
    def get_item_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        elif obj.item_type == 'PACKAGING_MATERIAL':
            return obj.packaging_material.name if obj.packaging_material else 'N/A'
        else:
            return obj.product_variant.name if obj.product_variant else 'N/A'
    
    def get_unit_code(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.unit.code if obj.raw_material else 'N/A'
        elif obj.item_type == 'PACKAGING_MATERIAL':
            return obj.packaging_material.unit.code if obj.packaging_material else 'N/A'
        else:
            return obj.product_variant.unit.code if obj.product_variant else 'N/A'


class StockMovementSerializer(serializers.ModelSerializer):
    item_name = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    location_code = serializers.CharField(source='location.code', read_only=True)
    location_name = serializers.CharField(source='location.name', read_only=True)
    to_location_code = serializers.CharField(source='to_location.code', read_only=True)
    to_location_name = serializers.CharField(source='to_location.name', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    
    class Meta:
        model = StockMovement
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'is_posted', 'posted_at']
    
    def get_item_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        elif obj.item_type == 'PACKAGING_MATERIAL':
            return obj.packaging_material.name if obj.packaging_material else 'N/A'
        else:
            return obj.product_variant.name if obj.product_variant else 'N/A'


class StockMovementCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating stock movements."""
    
    class Meta:
        model = StockMovement
        fields = [
            'date', 'movement_type', 'source_document_type', 'source_document_id',
            'source_document_ref', 'item_type', 'raw_material', 'packaging_material',
            'product_variant', 'quantity', 'unit', 'unit_cost', 'batch', 'location',
            'to_location', 'remarks'
        ]
    
    def validate(self, attrs):
        # Validate item reference matches type
        item_type = attrs.get('item_type')
        if item_type == 'RAW_MATERIAL' and not attrs.get('raw_material'):
            raise serializers.ValidationError({'raw_material': 'Required for RAW_MATERIAL type.'})
        elif item_type == 'PACKAGING_MATERIAL' and not attrs.get('packaging_material'):
            raise serializers.ValidationError({'packaging_material': 'Required for PACKAGING_MATERIAL type.'})
        elif item_type in ['FINISHED_GOOD', 'WIP'] and not attrs.get('product_variant'):
            raise serializers.ValidationError({'product_variant': 'Required for FINISHED_GOOD/WIP type.'})
        
        # Validate quantity not zero
        if attrs.get('quantity') == 0:
            raise serializers.ValidationError({'quantity': 'Quantity cannot be zero.'})
        
        return attrs


class StockAdjustmentLineSerializer(serializers.ModelSerializer):
    item_name = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    location_code = serializers.CharField(source='location.code', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    
    class Meta:
        model = StockAdjustmentLine
        fields = '__all__'
        read_only_fields = ['id']
    
    def get_item_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        elif obj.item_type == 'PACKAGING_MATERIAL':
            return obj.packaging_material.name if obj.packaging_material else 'N/A'
        else:
            return obj.product_variant.name if obj.product_variant else 'N/A'


class StockAdjustmentSerializer(serializers.ModelSerializer):
    lines = StockAdjustmentLineSerializer(many=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    
    class Meta:
        model = StockAdjustment
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'is_posted', 'posted_at']
    
    def create(self, validated_data):
        lines_data = validated_data.pop('lines')
        adjustment = StockAdjustment.objects.create(**validated_data)
        for line_data in lines_data:
            StockAdjustmentLine.objects.create(adjustment=adjustment, **line_data)
        return adjustment
    
    def update(self, instance, validated_data):
        lines_data = validated_data.pop('lines', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if lines_data is not None:
            instance.lines.all().delete()
            for line_data in lines_data:
                StockAdjustmentLine.objects.create(adjustment=instance, **line_data)
        
        return instance


class StockLedgerSerializer(serializers.Serializer):
    """Serializer for stock ledger entries."""
    date = serializers.DateTimeField()
    movement_number = serializers.CharField()
    movement_type = serializers.CharField()
    source_document = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=20, decimal_places=4)
    unit = serializers.CharField()
    unit_cost = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_value = serializers.DecimalField(max_digits=20, decimal_places=4)
    running_balance = serializers.DecimalField(max_digits=20, decimal_places=4)
    created_by = serializers.CharField()


class StockBalanceSerializer(serializers.Serializer):
    """Serializer for stock balance summary."""
    item_type = serializers.CharField()
    item_code = serializers.CharField()
    item_name = serializers.CharField()
    location_code = serializers.CharField()
    location_name = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=20, decimal_places=4)
    value = serializers.DecimalField(max_digits=20, decimal_places=4)
    avg_cost = serializers.DecimalField(max_digits=20, decimal_places=4)
    unit = serializers.CharField()
    batch_number = serializers.CharField(allow_null=True)
    last_movement_date = serializers.DateTimeField(allow_null=True)