# Purchases app serializers
from rest_framework import serializers
from .models import (
    PurchaseOrder, PurchaseOrderItem,
    PurchaseReceipt, PurchaseReceiptItem
)
from apps.masters.serializers import (
    SupplierSerializer, RawMaterialSerializer,
    PackagingMaterialSerializer, UnitOfMeasurementSerializer
)
from apps.accounts.serializers import UserSerializer
from decimal import Decimal


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    material_code = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    discount_amount = serializers.DecimalField(max_digits=12, decimal_places=4, read_only=True)
    taxable_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    tax_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = PurchaseOrderItem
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


class PurchaseOrderItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderItem
        fields = ['item_type', 'raw_material', 'packaging_material', 'quantity', 'unit', 
                 'unit_price', 'gst_rate', 'discount_percent']
    
    def validate(self, attrs):
        item_type = attrs.get('item_type')
        if item_type == 'RAW_MATERIAL' and not attrs.get('raw_material'):
            raise serializers.ValidationError({'raw_material': 'Required for RAW_MATERIAL type.'})
        elif item_type == 'PACKAGING_MATERIAL' and not attrs.get('packaging_material'):
            raise serializers.ValidationError({'packaging_material': 'Required for PACKAGING_MATERIAL type.'})
        return attrs


class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = PurchaseOrderItemSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    supplier_code = serializers.CharField(source='supplier.code', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    receipts_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PurchaseOrder
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'subtotal', 'tax_amount', 'total_amount',
                           'approved_by', 'approved_at']
    
    def get_receipts_count(self, obj):
        return obj.receipts.count()


class PurchaseOrderCreateSerializer(serializers.ModelSerializer):
    items = PurchaseOrderItemCreateSerializer(many=True, write_only=True)
    
    class Meta:
        model = PurchaseOrder
        fields = ['supplier', 'order_date', 'expected_date', 'notes', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        validated_data['created_by'] = self.context['request'].user
        validated_data['status'] = 'DRAFT'
        order = PurchaseOrder.objects.create(**validated_data)
        
        for item_data in items_data:
            PurchaseOrderItem.objects.create(order=order, **item_data)
        
        order.calculate_totals()
        return order


class PurchaseReceiptItemSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    
    class Meta:
        model = PurchaseReceiptItem
        fields = '__all__'
        read_only_fields = ['id', 'discount_amount', 'taxable_amount', 'tax_amount', 'line_total']
    
    def get_material_name(self, obj):
        if obj.item_type == 'RAW_MATERIAL':
            return obj.raw_material.name if obj.raw_material else 'N/A'
        return obj.packaging_material.name if obj.packaging_material else 'N/A'


class PurchaseReceiptSerializer(serializers.ModelSerializer):
    items = PurchaseReceiptItemSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    purchase_order_number = serializers.CharField(source='purchase_order.order_number', read_only=True)
    received_by_name = serializers.CharField(source='received_by.get_full_name', read_only=True)
    verified_by_name = serializers.CharField(source='verified_by.get_full_name', read_only=True)
    
    class Meta:
        model = PurchaseReceipt
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'subtotal', 'tax_amount', 'total_amount',
                           'verified_by', 'verified_at']


class PurchaseReceiptCreateSerializer(serializers.ModelSerializer):
    items = serializers.ListField(child=serializers.DictField(), write_only=True, required=False)
    
    class Meta:
        model = PurchaseReceipt
        fields = ['purchase_order', 'receipt_date', 'supplier_invoice_number', 
                 'supplier_invoice_date', 'notes', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items', None)
        validated_data['received_by'] = self.context['request'].user
        validated_data['status'] = 'PENDING'
        validated_data['supplier'] = validated_data['purchase_order'].supplier
        receipt = PurchaseReceipt.objects.create(**validated_data)
        
        if items_data:
            from .services import PurchaseService
            PurchaseService.create_receipt(
                purchase_order=receipt.purchase_order,
                receipt_date=receipt.receipt_date,
                supplier_invoice_number=receipt.supplier_invoice_number,
                supplier_invoice_date=receipt.supplier_invoice_date,
                items=items_data,
                received_by=receipt.received_by,
            )
        
        receipt.calculate_totals()
        return receipt


class PurchaseReceiptPostSerializer(serializers.Serializer):
    location = serializers.IntegerField()