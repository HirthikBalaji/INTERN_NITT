# Sales app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Q
from django.utils import timezone
from decimal import Decimal
from .models import (
    SalesOrder, SalesOrderItem, SalesApproval,
    Invoice, InvoiceItem, Dispatch, DispatchItem,
    SalesReturn, SalesReturnItem
)
from .serializers import (
    SalesOrderSerializer, SalesOrderCreateSerializer,
    SalesApprovalSerializer,
    InvoiceSerializer, InvoiceCreateSerializer,
    DispatchSerializer, DispatchCreateSerializer,
    SalesReturnSerializer, SalesReturnCreateSerializer
)
from .services import SalesService
from apps.inventory.models import StockLocation
from apps.core.permissions import SalesOperations, OwnerAdminWrite


class SalesOrderViewSet(viewsets.ModelViewSet):
    queryset = SalesOrder.objects.select_related(
        'customer', 'salesman', 'price_list', 'approved_by'
    ).prefetch_related('items__product_variant', 'approvals__performed_by').all()
    serializer_class = SalesOrderSerializer
    permission_classes = [SalesOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'customer', 'salesman']
    search_fields = ['order_number', 'customer__name', 'customer__code']
    ordering_fields = ['order_date', 'created_at', 'total_amount']
    ordering = ['-order_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SalesOrderCreateSerializer
        return SalesOrderSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(
                salesman=user,
                customer__salesman_assignments__salesman=user,
                customer__salesman_assignments__is_active=True,
            ).distinct()
        return self.queryset.none()
    
    def perform_create(self, serializer):
        customer = serializer.validated_data.get('customer')
        if self.request.user.is_salesman() and not customer.salesman_assignments.filter(
            salesman=self.request.user, is_active=True
        ).exists():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('This customer is not assigned to you.')
        serializer.save(salesman=self.request.user)
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit order for approval."""
        order = self.get_object()
        try:
            SalesService.submit_order(order, request.user)
            return Response({'detail': 'Order submitted for approval.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve order (admin only)."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        order = self.get_object()
        try:
            SalesService.approve_order(order, request.user)
            return Response({'detail': 'Order approved.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject order (admin only)."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        order = self.get_object()
        reason = request.data.get('reason', 'No reason provided')
        try:
            SalesService.reject_order(order, request.user, reason)
            return Response({'detail': 'Order rejected.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def generate_invoice(self, request, pk=None):
        """Generate invoice from approved order (admin only)."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        order = self.get_object()
        try:
            invoice = SalesService.generate_invoice(order, request.user)
            return Response({'detail': 'Invoice generated.', 'invoice': InvoiceSerializer(invoice).data})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        """Get current user's orders (for salesmen)."""
        if not request.user.is_salesman():
            return Response({'detail': 'Only salesmen can access this.'}, status=status.HTTP_403_FORBIDDEN)
        
        orders = self.get_queryset().filter(salesman=request.user)
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending_approval(self, request):
        """Get orders pending approval (for admins)."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        orders = self.get_queryset().filter(status='SUBMITTED')
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.select_related(
        'sales_order', 'customer', 'posted_by', 'cancelled_by'
    ).prefetch_related('items__product_variant', 'dispatches').all()
    serializer_class = InvoiceSerializer
    permission_classes = [SalesOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'customer', 'financial_year']
    search_fields = ['invoice_number', 'customer__name', 'sales_order__order_number']
    ordering_fields = ['date', 'created_at', 'total_amount']
    ordering = ['-date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return InvoiceCreateSerializer
        return InvoiceSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(sales_order__salesman=user)
        return self.queryset.none()
    
    def perform_create(self, serializer):
        if not (self.request.user.is_admin() or self.request.user.is_owner()):
            raise PermissionDenied('Only factory admins can create invoices.')
        serializer.save()

    def perform_update(self, serializer):
        if serializer.instance.status != 'DRAFT':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Only draft invoices can be modified.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status == 'POSTED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted invoices cannot be deleted; cancel and issue a credit note.'})
        instance.delete()

    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post a draft invoice."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        invoice = self.get_object()
        try:
            SalesService.post_invoice(invoice, request.user)
            return Response({'detail': 'Invoice posted successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a posted invoice."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        invoice = self.get_object()
        if invoice.status != 'POSTED':
            return Response({'detail': 'Only posted invoices can be cancelled.'}, status=status.HTTP_400_BAD_REQUEST)
        
        reason = request.data.get('reason', 'No reason provided')
        invoice.status = 'CANCELLED'
        invoice.cancelled_at = timezone.now()
        invoice.cancelled_by = request.user
        invoice.cancellation_reason = reason
        invoice.save()
        
        # Update order status
        invoice.sales_order.status = 'APPROVED'
        invoice.sales_order.save()
        
        return Response({'detail': 'Invoice cancelled.'})
    
    @action(detail=True, methods=['get'])
    def pdf(self, request, pk=None):
        """Generate PDF for invoice."""
        self.get_object()  # enforces queryset visibility and object permissions
        # PDF generation would be implemented here
        return Response({'detail': 'PDF generation not implemented yet.'}, status=status.HTTP_501_NOT_IMPLEMENTED)


class DispatchViewSet(viewsets.ModelViewSet):
    queryset = Dispatch.objects.select_related(
        'invoice', 'invoice__customer', 'dispatched_by'
    ).prefetch_related('items__invoice_item__product_variant').all()
    serializer_class = DispatchSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'invoice']
    search_fields = ['dispatch_number', 'invoice__invoice_number', 'invoice__customer__name']
    ordering_fields = ['dispatch_date', 'created_at']
    ordering = ['-dispatch_date', '-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(invoice__sales_order__salesman=user)
        return self.queryset.none()
    
    @action(detail=True, methods=['post'])
    def create_dispatch(self, request, pk=None):
        """Create dispatch for an invoice (admin only)."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        # Actually we need invoice_id, not dispatch_id
        invoice_id = request.data.get('invoice')
        if not invoice_id:
            return Response({'detail': 'invoice parameter required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            invoice = Invoice.objects.get(id=invoice_id)
        except Invoice.DoesNotExist:
            return Response({'detail': 'Invoice not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        items_data = request.data.get('items', [])
        if not items_data:
            return Response({'detail': 'items required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        location_id = request.data.get('location')
        try:
            location = StockLocation.objects.get(id=location_id)
        except StockLocation.DoesNotExist:
            return Response({'detail': 'Location not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            dispatch = SalesService.create_dispatch(
                invoice=invoice,
                items=items_data,
                location=location,
                dispatched_by=request.user,
                transporter_name=request.data.get('transporter_name', ''),
                vehicle_number=request.data.get('vehicle_number', ''),
                lr_number=request.data.get('lr_number', ''),
                notes=request.data.get('notes', '')
            )
            return Response(DispatchSerializer(dispatch).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class SalesReturnViewSet(viewsets.ModelViewSet):
    queryset = SalesReturn.objects.select_related(
        'invoice', 'customer', 'created_by', 'approved_by'
    ).prefetch_related('items__invoice_item__product_variant').all()
    serializer_class = SalesReturnSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'customer', 'invoice']
    search_fields = ['return_number', 'invoice__invoice_number', 'customer__name']
    ordering_fields = ['return_date', 'created_at']
    ordering = ['-return_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SalesReturnCreateSerializer
        return SalesReturnSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin() or user.is_accountant():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(invoice__sales_order__salesman=user)
        return self.queryset.none()
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        invoice = Invoice.objects.filter(id=data['invoice']).first()
        if not invoice:
            raise ValidationError({'invoice': 'Invoice not found.'})
        if invoice.status != 'POSTED':
            raise ValidationError({'invoice': 'Only posted invoices can be returned.'})

        location = StockLocation.objects.first()
        if not location:
            raise ValidationError({'location': 'No stock location is configured.'})

        try:
            return_order = SalesService.process_sales_return(
                invoice=invoice,
                customer=invoice.customer,
                items=data['items'],
                reason=data['reason'],
                created_by=request.user,
                location=location,
            )
        except ValueError as exc:
            raise ValidationError({'detail': str(exc)})

        return Response(SalesReturnSerializer(return_order).data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'])
    def process_return(self, request):
        """Process a sales return."""
        if not request.user.is_admin() and not request.user.is_owner():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        invoice_id = request.data.get('invoice')
        customer_id = request.data.get('customer')
        items = request.data.get('items', [])
        reason = request.data.get('reason', '')
        
        if not all([invoice_id, customer_id, items, reason]):
            return Response({'detail': 'invoice, customer, items, and reason required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            invoice = Invoice.objects.get(id=invoice_id)
            customer = invoice.customer
        except (Invoice.DoesNotExist, Customer.DoesNotExist):
            return Response({'detail': 'Invoice or customer not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        location = StockLocation.objects.first()
        if not location:
            return Response({'detail': 'No stock location configured.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            return_order = SalesService.process_sales_return(
                invoice=invoice,
                customer=customer,
                items=items,
                reason=reason,
                created_by=request.user,
                location=location
            )
            return Response(SalesReturnSerializer(return_order).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# Import missing model
from apps.masters.models import Customer