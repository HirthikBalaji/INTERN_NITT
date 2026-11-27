# Sales app serializers
from rest_framework import serializers
from .models import (
    SalesOrder, SalesOrderItem, SalesApproval,
    Invoice, InvoiceItem, Dispatch, DispatchItem,
    SalesReturn, SalesReturnItem
)
from apps.masters.serializers import CustomerSerializer, ProductVariantSerializer, PriceListSerializer
from apps.accounts.serializers import UserSerializer
from decimal import Decimal


class SalesOrderItemSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    unit_code = serializers.CharField(source='product_variant.unit.code', read_only=True)
    discount_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    taxable_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    tax_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = SalesOrderItem
        fields = '__all__'
        read_only_fields = ['id']


class SalesOrderItemCreateSerializer(serializers.ModelSerializer):
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))
    discount_percent = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal('0'), max_value=Decimal('100'), default=Decimal('0')
    )

    class Meta:
        model = SalesOrderItem
        fields = ['product_variant', 'quantity', 'discount_percent']


class SalesApprovalSerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(source='performed_by.get_full_name', read_only=True)
    
    class Meta:
        model = SalesApproval
        fields = '__all__'
        read_only_fields = ['id', 'performed_at']


class SalesOrderSerializer(serializers.ModelSerializer):
    items = SalesOrderItemSerializer(many=True, read_only=True)
    approvals = SalesApprovalSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_code = serializers.CharField(source='customer.code', read_only=True)
    salesman_name = serializers.CharField(source='salesman.get_full_name', read_only=True)
    price_list_name = serializers.CharField(source='price_list.name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    invoices_count = serializers.SerializerMethodField()
    
    class Meta:
        model = SalesOrder
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'subtotal', 'tax_amount', 'total_amount',
                           'approved_by', 'approved_at']
    
    def get_invoices_count(self, obj):
        return obj.invoices.count()


class SalesOrderCreateSerializer(serializers.ModelSerializer):
    items = SalesOrderItemCreateSerializer(many=True, write_only=True)
    
    class Meta:
        model = SalesOrder
        fields = ['customer', 'price_list', 'order_date', 'required_date', 'notes', 'items']
    
    def create(self, validated_data):
        from apps.sales.services import SalesService
        items_data = validated_data.pop('items')
        request = self.context['request']
        return SalesService.create_sales_order(
            customer=validated_data['customer'],
            salesman=request.user,
            price_list=validated_data['price_list'],
            items=items_data,
            order_date=validated_data.get('order_date'),
            required_date=validated_data.get('required_date'),
            notes=validated_data.get('notes', ''),
        )

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError('At least one order item is required.')
        for item in items:
            if item['quantity'] <= 0:
                raise serializers.ValidationError({'quantity': 'Quantity must be positive.'})
            if item['discount_percent'] < 0 or item['discount_percent'] > 100:
                raise serializers.ValidationError({'discount_percent': 'Discount must be between 0 and 100.'})
        return items


class InvoiceItemSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='product_variant.name', read_only=True)
    unit_code = serializers.CharField(source='product_variant.unit.code', read_only=True)
    
    class Meta:
        model = InvoiceItem
        fields = '__all__'
        read_only_fields = ['id', 'discount_amount', 'taxable_amount', 'cgst_rate', 'sgst_rate',
                           'igst_rate', 'cgst_amount', 'sgst_amount', 'igst_amount', 'total_amount']


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    sales_order_number = serializers.CharField(source='sales_order.order_number', read_only=True)
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    is_intra_state = serializers.BooleanField(read_only=True)
    dispatches_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'subtotal', 'cgst_amount', 'sgst_amount',
                           'igst_amount', 'total_tax', 'total_amount', 'amount_in_words',
                           'posted_by', 'posted_at', 'cancelled_by', 'cancelled_at']
    
    def get_dispatches_count(self, obj):
        return obj.dispatches.count()


class InvoiceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = ['sales_order', 'date', 'due_date', 'notes']


class DispatchItemSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='invoice_item.product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='invoice_item.product_variant.name', read_only=True)
    unit_code = serializers.CharField(source='invoice_item.product_variant.unit.code', read_only=True)
    invoiced_quantity = serializers.DecimalField(source='invoice_item.quantity', max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = DispatchItem
        fields = '__all__'
        read_only_fields = ['id']


class DispatchSerializer(serializers.ModelSerializer):
    items = DispatchItemSerializer(many=True, read_only=True)
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)
    customer_name = serializers.CharField(source='invoice.customer.name', read_only=True)
    dispatched_by_name = serializers.CharField(source='dispatched_by.get_full_name', read_only=True)
    
    class Meta:
        model = Dispatch
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class DispatchCreateSerializer(serializers.Serializer):
    invoice_item = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2)


class SalesReturnItemSerializer(serializers.ModelSerializer):
    product_variant_code = serializers.CharField(source='invoice_item.product_variant.code', read_only=True)
    product_variant_name = serializers.CharField(source='invoice_item.product_variant.name', read_only=True)
    
    class Meta:
        model = SalesReturnItem
        fields = '__all__'
        read_only_fields = ['id', 'line_total']


class SalesReturnSerializer(serializers.ModelSerializer):
    items = SalesReturnItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    
    class Meta:
        model = SalesReturn
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'total_amount', 'approved_by', 'approved_at']


class SalesReturnItemInputSerializer(serializers.Serializer):
    invoice_item = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))


class SalesReturnCreateSerializer(serializers.Serializer):
    invoice = serializers.IntegerField()
    customer = serializers.IntegerField(required=False)
    reason = serializers.CharField()
    items = SalesReturnItemInputSerializer(many=True)