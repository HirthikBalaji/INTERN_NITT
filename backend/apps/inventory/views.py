# Inventory app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum
from decimal import Decimal
from .models import (
    StockLocation, InventoryItem, StockMovement, Batch,
    StockAdjustment, StockAdjustmentLine
)
from .serializers import (
    StockLocationSerializer, InventoryItemSerializer,
    StockMovementSerializer, StockMovementCreateSerializer,
    BatchSerializer, StockAdjustmentSerializer,
    StockAdjustmentLineSerializer, StockLedgerSerializer,
    StockBalanceSerializer
)
from .services import InventoryService
from apps.core.permissions import ProductionOperations, OwnerAdminWrite


class StockLocationViewSet(viewsets.ModelViewSet):
    queryset = StockLocation.objects.all()
    serializer_class = StockLocationSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['code', 'name']
    ordering = ['code']


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.select_related(
        'raw_material', 'packaging_material', 'product_variant', 'unit',
        'supplier', 'purchase_receipt', 'production_run'
    ).all()
    serializer_class = BatchSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['item_type', 'is_active', 'supplier']
    search_fields = ['batch_number', 'raw_material__name', 'packaging_material__name', 'product_variant__name']
    ordering = ['-created_at']


class InventoryItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InventoryItem.objects.select_related(
        'raw_material', 'packaging_material', 'product_variant',
        'location', 'batch', 'raw_material__unit',
        'packaging_material__unit', 'product_variant__unit'
    ).all()
    serializer_class = InventoryItemSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['item_type', 'location']
    search_fields = ['raw_material__code', 'raw_material__name',
                     'packaging_material__code', 'packaging_material__name',
                     'product_variant__code', 'product_variant__name']
    ordering_fields = ['current_quantity', 'current_value', 'last_movement_date']
    ordering = ['item_type', 'location', 'current_quantity']
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get stock summary grouped by item type."""
        item_type = request.query_params.get('item_type')
        location_id = request.query_params.get('location')
        
        queryset = self.get_queryset()
        if item_type:
            queryset = queryset.filter(item_type=item_type)
        if location_id:
            queryset = queryset.filter(location_id=location_id)
        
        summary = queryset.values('item_type').annotate(
            total_quantity=Sum('current_quantity'),
            total_value=Sum('current_value')
        )
        
        return Response(summary)
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Get items below reorder level."""
        queryset = self.get_queryset()
        # This would need reorder level from master data
        # For now, return items with very low stock
        low_stock = queryset.filter(current_quantity__lt=10)
        serializer = self.get_serializer(low_stock, many=True)
        return Response(serializer.data)


class StockMovementViewSet(viewsets.ModelViewSet):
    queryset = StockMovement.objects.select_related(
        'raw_material', 'packaging_material', 'product_variant',
        'unit', 'location', 'to_location', 'batch',
        'created_by', 'approved_by'
    ).all()
    serializer_class = StockMovementSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['movement_type', 'item_type', 'location', 'is_posted', 'source_document_type']
    search_fields = ['movement_number', 'source_document_ref', 'remarks',
                     'raw_material__name', 'packaging_material__name', 'product_variant__name']
    ordering_fields = ['date', 'created_at', 'quantity']
    ordering = ['-date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return StockMovementCreateSerializer
        return StockMovementSerializer
    
    def perform_update(self, serializer):
        if serializer.instance.is_posted:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted stock movements are immutable; create a reversal instead.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_posted:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted stock movements cannot be deleted; create a reversal instead.'})
        instance.delete()

    def perform_create(self, serializer):
        movement = serializer.save(created_by=self.request.user)
        # Auto-post if user has permission
        if self.request.user.is_admin() or self.request.user.is_supervisor() or self.request.user.is_owner():
            InventoryService.post_movement(movement)
    
    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post a draft movement."""
        movement = self.get_object()
        if movement.is_posted:
            return Response({'detail': 'Movement already posted.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            InventoryService.post_movement(movement)
            return Response({'detail': 'Movement posted successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def reverse(self, request, pk=None):
        """Reverse a posted movement."""
        movement = self.get_object()
        if not movement.is_posted:
            return Response({'detail': 'Can only reverse posted movements.'}, status=status.HTTP_400_BAD_REQUEST)
        
        reason = request.data.get('reason', 'No reason provided')
        try:
            reversal = InventoryService.reverse_movement(movement, request.user, reason)
            return Response(StockMovementSerializer(reversal).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def ledger(self, request):
        """Get stock ledger for an item."""
        item_type = request.query_params.get('item_type')
        location_id = request.query_params.get('location')
        raw_material_id = request.query_params.get('raw_material')
        packaging_material_id = request.query_params.get('packaging_material')
        product_variant_id = request.query_params.get('product_variant')
        batch_id = request.query_params.get('batch')
        from_date = request.query_params.get('from_date')
        to_date = request.query_params.get('to_date')
        
        if not item_type or not location_id:
            return Response(
                {'detail': 'item_type and location are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        refs = {}
        if item_type == 'RAW_MATERIAL' and raw_material_id:
            refs['raw_material_id'] = raw_material_id
        elif item_type == 'PACKAGING_MATERIAL' and packaging_material_id:
            refs['packaging_material_id'] = packaging_material_id
        elif item_type in ['FINISHED_GOOD', 'WIP'] and product_variant_id:
            refs['product_variant_id'] = product_variant_id
        
        if batch_id:
            refs['batch_id'] = batch_id
        
        ledger = InventoryService.get_stock_ledger(item_type, location_id, **refs)
        
        # Filter by date if provided
        if from_date:
            ledger = [l for l in ledger if l['date'].date() >= from_date]
        if to_date:
            ledger = [l for l in ledger if l['date'].date() <= to_date]
        
        serializer = StockLedgerSerializer(ledger, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def balance(self, request):
        """Get stock balance for an item."""
        item_type = request.query_params.get('item_type')
        location_id = request.query_params.get('location')
        raw_material_id = request.query_params.get('raw_material')
        packaging_material_id = request.query_params.get('packaging_material')
        product_variant_id = request.query_params.get('product_variant')
        batch_id = request.query_params.get('batch')
        
        if not item_type or not location_id:
            return Response(
                {'detail': 'item_type and location are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        refs = {}
        if item_type == 'RAW_MATERIAL' and raw_material_id:
            refs['raw_material_id'] = raw_material_id
        elif item_type == 'PACKAGING_MATERIAL' and packaging_material_id:
            refs['packaging_material_id'] = packaging_material_id
        elif item_type in ['FINISHED_GOOD', 'WIP'] and product_variant_id:
            refs['product_variant_id'] = product_variant_id
        
        if batch_id:
            refs['batch_id'] = batch_id
        
        balance = InventoryService.get_stock_balance(item_type, location_id, **refs)
        return Response(balance)


class StockAdjustmentViewSet(viewsets.ModelViewSet):
    queryset = StockAdjustment.objects.prefetch_related('lines').select_related(
        'created_by', 'approved_by'
    ).all()
    serializer_class = StockAdjustmentSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['reason', 'is_posted']
    search_fields = ['adjustment_number', 'reason_description']
    ordering = ['-date', '-created_at']
    
    def perform_update(self, serializer):
        if serializer.instance.is_posted:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted adjustments are immutable.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_posted:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Posted adjustments cannot be deleted.'})
        instance.delete()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post the adjustment and create stock movements."""
        adjustment = self.get_object()
        if adjustment.is_posted:
            return Response({'detail': 'Adjustment already posted.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            InventoryService.post_adjustment(adjustment, request.user)
            return Response({'detail': 'Adjustment posted successfully.'})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)