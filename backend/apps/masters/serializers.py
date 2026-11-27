# Masters app serializers
from rest_framework import serializers
from .models import (
    UnitOfMeasurement, ProductCategory, Product, ProductVariant,
    Customer, Supplier, RawMaterial, PackagingMaterial,
    PriceList, ProductPrice
)
from decimal import Decimal


class UnitOfMeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitOfMeasurement
        fields = '__all__'
        read_only_fields = ['id']


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = '__all__'
        read_only_fields = ['id']


class ProductSerializer(serializers.ModelSerializer):
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    variants_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_variants_count(self, obj):
        return obj.variants.filter(is_active=True).count()


class ProductVariantSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source='product.code', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    
    class Meta:
        model = ProductVariant
        fields = '__all__'
        read_only_fields = ['id']


class CustomerSerializer(serializers.ModelSerializer):
    is_interstate = serializers.BooleanField(read_only=True)
    outstanding_balance = serializers.SerializerMethodField()
    
    class Meta:
        model = Customer
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_outstanding_balance(self, obj):
        # This will be calculated from payments app
        return Decimal('0')


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class RawMaterialSerializer(serializers.ModelSerializer):
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    
    class Meta:
        model = RawMaterial
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class PackagingMaterialSerializer(serializers.ModelSerializer):
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    
    class Meta:
        model = PackagingMaterial
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class PriceListSerializer(serializers.ModelSerializer):
    product_prices_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PriceList
        fields = '__all__'
        read_only_fields = ['id']
    
    def get_product_prices_count(self, obj):
        return obj.product_prices.count()


class ProductPriceSerializer(serializers.ModelSerializer):
    price_list_name = serializers.CharField(source='price_list.name', read_only=True)
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    
    class Meta:
        model = ProductPrice
        fields = '__all__'
        read_only_fields = ['id']