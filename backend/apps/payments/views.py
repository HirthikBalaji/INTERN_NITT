# Payments app views
from decimal import Decimal

from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import Payment, PaymentAllocation, CustomerReceivable, Expense, CostAllocation
from .serializers import (
    PaymentSerializer, PaymentCreateSerializer,
    PaymentAllocationSerializer, PaymentAllocationCreateSerializer,
    CustomerReceivableSerializer,
    ExpenseSerializer, ExpenseCreateSerializer,
    CostAllocationSerializer, CostAllocationCreateSerializer
)
from .services import PaymentService, ExpenseService
from apps.core.permissions import AccountingOperations


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.select_related(
        'customer', 'received_by', 'posted_by', 'cancelled_by'
    ).prefetch_related('allocations__invoice').all()
    serializer_class = PaymentSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'customer', 'payment_mode']
    search_fields = ['payment_number', 'customer__name', 'reference_number']
    ordering_fields = ['payment_date', 'created_at', 'amount']
    ordering = ['-payment_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentCreateSerializer
        return PaymentSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(customer__salesman_assignments__salesman=user)
        return self.queryset.none()
    
    def perform_update(self, serializer):
        if serializer.instance.status == 'POSTED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted payments are immutable; cancel and reverse instead.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status == 'POSTED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted payments cannot be deleted; cancel and reverse instead.'})
        instance.delete()

    def perform_create(self, serializer):
        serializer.save(received_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post a pending payment."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_accountant():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        payment = self.get_object()
        try:
            PaymentService.post_payment(payment, request.user)
            return Response({'detail': 'Payment posted successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def allocate(self, request, pk=None):
        """Allocate payment to invoices."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_accountant():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        payment = self.get_object()
        serializer = PaymentAllocationCreateSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        
        try:
            allocations = PaymentService.allocate_payment(payment, serializer.validated_data, request.user)
            return Response({
                'detail': f'{len(allocations)} allocation(s) created.',
                'allocations': PaymentAllocationSerializer(allocations, many=True).data
            })
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def auto_allocate(self, request, pk=None):
        """Auto-allocate payment to oldest invoices (FIFO)."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_accountant():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        payment = self.get_object()
        try:
            allocations = PaymentService.auto_allocate_payment(payment, request.user)
            return Response({
                'detail': f'{len(allocations)} allocation(s) created.',
                'allocations': PaymentAllocationSerializer(allocations, many=True).data
            })
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a posted payment."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        payment = self.get_object()
        reason = request.data.get('reason', 'No reason provided')
        
        try:
            PaymentService.cancel_payment(payment, request.user, reason)
            return Response({'detail': 'Payment cancelled.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CustomerReceivableViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CustomerReceivable.objects.select_related('customer').all()
    serializer_class = CustomerReceivableSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['customer__state']
    search_fields = ['customer__name', 'customer__code']
    ordering = ['-total_outstanding']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(customer__salesman_assignments__salesman=user)
        return self.queryset.none()
    
    @action(detail=True, methods=['post'])
    def refresh(self, request, pk=None):
        """Refresh the receivable balance."""
        receivable = self.get_object()
        receivable.refresh_balance()
        return Response({'detail': 'Balance refreshed.', 'total_outstanding': receivable.total_outstanding})
    
    @action(detail=False, methods=['get'])
    def ageing_report(self, request):
        """Get ageing report for all customers."""
        receivables = self.get_queryset()
        report = []
        total_outstanding = Decimal('0')
        
        for r in receivables:
            ageing = r.calculate_ageing()
            if ageing['total'] > 0:
                report.append({
                    'customer_code': r.customer.code,
                    'customer_name': r.customer.name,
                    'customer_state': r.customer.state,
                    'buckets': ageing['buckets'],
                    'total': ageing['total'],
                })
                total_outstanding += ageing['total']
        
        return Response({
            'customers': report,
            'grand_total': total_outstanding,
        })


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.select_related('production_run', 'recorded_by').prefetch_related('cost_allocations__production_run').all()
    serializer_class = ExpenseSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'production_run']
    search_fields = ['expense_number', 'description', 'vendor_name']
    ordering_fields = ['date', 'created_at', 'amount']
    ordering = ['-date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ExpenseCreateSerializer
        return ExpenseSerializer
    
    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def allocate_cost(self, request, pk=None):
        """Allocate expense to production run."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_supervisor():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        expense = self.get_object()
        serializer = CostAllocationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            ExpenseService.allocate_cost(
                production_run_id=serializer.validated_data['production_run'],
                expense=expense,
                amount=serializer.validated_data['amount'],
                allocated_by=request.user
            )
            return Response({'detail': 'Cost allocated successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CostAllocationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CostAllocation.objects.select_related('production_run', 'expense', 'allocated_by').all()
    serializer_class = CostAllocationSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['production_run', 'expense__category']
    ordering = ['-allocated_at']