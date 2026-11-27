# Costing app serializers
from rest_framework import serializers
from .models import ProductCosting, ProductionRunCosting, CostingMaterialDetail
from apps.masters.serializers import ProductVariantSerializer, RawMaterialSerializer, PackagingMaterialSerializer
from apps.production.serializers import ProductionRunSerializer


class CostingMaterialDetailSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    material_code = serializers.SerializerMethodField()
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    
    class Meta:
        model = CostingMaterialDetail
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


class ProductionRunCostingSerializer(serializers.ModelSerializer):
    production_run_number = serializers.CharField(source='production_run.run_number', read_only=True)
    product_variant_code = serializers.CharField(source='production_run.product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='production_run.product_variant.name', read_only=True)
    material_details = CostingMaterialDetailSerializer(many=True, read_only=True)
    calculated_by_name = serializers.CharField(source='calculated_by.get_full_name', read_only=True)
    
    class Meta:
        model = ProductionRunCosting
        fields = '__all__'
        read_only_fields = ['id', 'calculated_at']


class ProductCostingSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    product_code = serializers.CharField(source='product_variant.product.code', read_only=True)
    product_name = serializers.CharField(source='product_variant.product.name', read_only=True)
    unit_code = serializers.CharField(source='product_variant.unit.code', read_only=True)
    last_calculated_by_name = serializers.CharField(source='last_calculated_by.get_full_name', read_only=True)
    
    class Meta:
        model = ProductCosting
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'gross_contribution', 'margin_percent']


class ProductCostingUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCosting
        fields = ['selling_price']


class CostComparisonSerializer(serializers.Serializer):
    product_variant = ProductVariantSerializer()
    bom_cost = serializers.DictField()
    actual_cost = serializers.DictField(allow_null=True)
    variance = serializers.DictField(allow_null=True)