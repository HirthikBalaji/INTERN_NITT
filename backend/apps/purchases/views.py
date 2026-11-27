# Purchases app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import (
    PurchaseOrder, PurchaseOrderItem,
    PurchaseReceipt, PurchaseReceiptItem
)
from .serializers import (
    PurchaseOrderSerializer, PurchaseOrderCreateSerializer,
    PurchaseReceiptSerializer, PurchaseReceiptCreateSerializer,
    PurchaseReceiptPostSerializer
)
from .services import PurchaseService
from apps.inventory.models import StockLocation
from apps.core.permissions import PurchaseOperations


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related(
        'supplier', 'created_by', 'approved_by'
    ).prefetch_related('items__raw_material', 'items__packaging_material', 'items__unit').all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [PurchaseOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'supplier']
    search_fields = ['order_number', 'supplier__name', 'supplier__code']
    ordering_fields = ['order_date', 'created_at', 'total_amount']
    ordering = ['-order_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PurchaseOrderCreateSerializer
        return PurchaseOrderSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a purchase order."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_supervisor():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        po = self.get_object()
        if po.status != 'DRAFT':
            return Response({'detail': 'Only draft orders can be approved.'}, status=status.HTTP_400_BAD_REQUEST)
        
        po.status = 'SENT'
        po.approved_by = request.user
        po.approved_at = timezone.now()
        po.save()
        return Response({'detail': 'Purchase order approved and sent.'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a purchase order."""
        po = self.get_object()
        if po.status in ['RECEIVED', 'CANCELLED']:
            return Response({'detail': f'Cannot cancel {po.get_status_display()} order.'}, status=status.HTTP_400_BAD_REQUEST)
        
        po.status = 'CANCELLED'
        po.save()
        return Response({'detail': 'Purchase order cancelled.'})


class PurchaseReceiptViewSet(viewsets.ModelViewSet):
    queryset = PurchaseReceipt.objects.select_related(
        'purchase_order', 'supplier', 'received_by', 'verified_by'
    ).prefetch_related(
        'items__raw_material', 'items__packaging_material', 'items__unit', 'items__batch'
    ).all()
    serializer_class = PurchaseReceiptSerializer
    permission_classes = [PurchaseOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'supplier', 'purchase_order']
    search_fields = ['receipt_number', 'supplier__name', 'purchase_order__order_number', 'supplier_invoice_number']
    ordering_fields = ['receipt_date', 'created_at', 'total_amount']
    ordering = ['-receipt_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PurchaseReceiptCreateSerializer
        return PurchaseReceiptSerializer
    
    def perform_update(self, serializer):
        if serializer.instance.status == 'POSTED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted purchase receipts are immutable.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status == 'POSTED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted purchase receipts cannot be deleted.'})
        instance.delete()

    def perform_create(self, serializer):
        serializer.save(received_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post a purchase receipt and update inventory."""
        if not request.user.is_admin() and not request.user.is_owner() and not request.user.is_supervisor():
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        
        receipt = self.get_object()
        serializer = PurchaseReceiptPostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        location_id = serializer.validated_data['location']
        try:
            location = StockLocation.objects.get(id=location_id)
        except StockLocation.DoesNotExist:
            return Response({'detail': 'Location not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            PurchaseService.post_receipt(receipt, location, request.user)
            return Response({'detail': 'Purchase receipt posted successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending receipts."""
        receipts = self.get_queryset().filter(status='PENDING')
        serializer = self.get_serializer(receipts, many=True)
        return Response(serializer.data)