# Payments app serializers
from rest_framework import serializers
from .models import Payment, PaymentAllocation, CustomerReceivable, Expense, CostAllocation
from apps.masters.serializers import CustomerSerializer
from apps.sales.serializers import InvoiceSerializer
from apps.accounts.serializers import UserSerializer
from decimal import Decimal


class PaymentAllocationSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)
    invoice_date = serializers.DateField(source='invoice.date', read_only=True)
    invoice_total = serializers.DecimalField(source='invoice.total_amount', max_digits=12, decimal_places=2, read_only=True)
    allocated_by_name = serializers.CharField(source='allocated_by.get_full_name', read_only=True)
    
    class Meta:
        model = PaymentAllocation
        fields = '__all__'
        read_only_fields = ['id', 'allocated_at']


class PaymentSerializer(serializers.ModelSerializer):
    allocations = PaymentAllocationSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_code = serializers.CharField(source='customer.code', read_only=True)
    received_by_name = serializers.CharField(source='received_by.get_full_name', read_only=True)
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    is_fully_allocated = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'unallocated_amount',
                           'posted_by', 'posted_at', 'cancelled_by', 'cancelled_at']


class PaymentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['customer', 'payment_date', 'payment_mode', 'amount', 
                 'reference_number', 'notes']
    
    def create(self, validated_data):
        validated_data['received_by'] = self.context['request'].user
        validated_data['status'] = 'PENDING'
        validated_data['unallocated_amount'] = validated_data['amount']
        return Payment.objects.create(**validated_data)


class PaymentAllocationCreateSerializer(serializers.Serializer):
    invoice = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class CustomerReceivableSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_code = serializers.CharField(source='customer.code', read_only=True)
    ageing = serializers.SerializerMethodField()
    
    class Meta:
        model = CustomerReceivable
        fields = '__all__'
        read_only_fields = ['id', 'updated_at']
    
    def get_ageing(self, obj):
        return obj.calculate_ageing()


class ExpenseSerializer(serializers.ModelSerializer):
    production_run_number = serializers.CharField(source='production_run.run_number', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True)
    cost_allocations = serializers.SerializerMethodField()
    
    class Meta:
        model = Expense
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_cost_allocations(self, obj):
        allocations = obj.cost_allocations.all()
        return [
            {
                'production_run': a.production_run.run_number,
                'amount': a.amount,
                'allocated_by': a.allocated_by.get_full_name() if a.allocated_by else None,
                'allocated_at': a.allocated_at,
            }
            for a in allocations
        ]


class CostAllocationSerializer(serializers.ModelSerializer):
    expense_number = serializers.CharField(source='expense.expense_number', read_only=True)
    expense_category = serializers.CharField(source='expense.category', read_only=True)
    production_run_number = serializers.CharField(source='production_run.run_number', read_only=True)
    allocated_by_name = serializers.CharField(source='allocated_by.get_full_name', read_only=True)
    
    class Meta:
        model = CostAllocation
        fields = '__all__'
        read_only_fields = ['id', 'allocated_at']


class ExpenseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['category', 'date', 'amount', 'description', 'vendor_name',
                 'vendor_gstin', 'reference_number', 'gst_amount', 'production_run']


class CostAllocationCreateSerializer(serializers.Serializer):
    production_run = serializers.IntegerField()
    expense = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)