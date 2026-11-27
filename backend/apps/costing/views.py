# Costing app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import ProductCosting, ProductionRunCosting, CostingMaterialDetail
from .serializers import (
    ProductCostingSerializer, ProductCostingUpdateSerializer,
    ProductionRunCostingSerializer, CostComparisonSerializer
)
from .services import CostingService
from apps.production.models import ProductionRun
from apps.core.permissions import AccountingOperations, CostingOperations


class ProductCostingViewSet(viewsets.ModelViewSet):
    queryset = ProductCosting.objects.select_related(
        'product_variant', 'product_variant__product', 'product_variant__unit', 'last_calculated_by'
    ).all()
    serializer_class = ProductCostingSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product_variant__product']
    search_fields = ['product_variant__code', 'product_variant__name', 'product_variant__product__name']
    ordering_fields = ['total_cost_per_packet', 'selling_price', 'margin_percent', 'last_calculated_at']
    ordering = ['product_variant__product__code', 'product_variant__code']
    
    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return ProductCostingUpdateSerializer
        return ProductCostingSerializer
    
    @action(detail=True, methods=['post'])
    def recalculate(self, request, pk=None):
        """Recalculate costing from latest production run."""
        costing = self.get_object()
        latest_run = costing.product_variant.production_runs.filter(
            status='COMPLETED'
        ).order_by('-actual_end_date').first()
        
        if not latest_run:
            return Response({'detail': 'No completed production runs found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            run_costing = CostingService.calculate_production_run_costing(latest_run, request.user)
            costing.total_cost_per_packet = run_costing.cost_per_packet
            costing.last_calculated_at = timezone.now()
            costing.last_calculated_by = request.user
            costing.calculation_notes = f"Recalculated from production run {latest_run.run_number}"
            costing.save()
            costing.calculate_margin()
            return Response(ProductCostingSerializer(costing).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def comparison(self, request, pk=None):
        """Get BOM vs actual cost comparison."""
        costing = self.get_object()
        comparison = CostingService.get_cost_comparison_report(costing.product_variant)
        return Response(comparison)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get all product costings summary."""
        costings = CostingService.get_all_product_costings()
        return Response(costings)


class ProductionRunCostingViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProductionRunCosting.objects.select_related(
        'production_run', 'production_run__product_variant', 'calculated_by'
    ).prefetch_related('material_details__raw_material', 'material_details__packaging_material', 'material_details__unit').all()
    serializer_class = ProductionRunCostingSerializer
    permission_classes = [CostingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['production_run__product_variant']
    search_fields = ['production_run__run_number', 'production_run__product_variant__name']
    ordering = ['-calculated_at']
    
    @action(detail=False, methods=['post'])
    def calculate(self, request):
        """Calculate costing for a production run."""
        run_id = request.data.get('production_run')
        if not run_id:
            return Response({'detail': 'production_run parameter required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            run = ProductionRun.objects.get(id=run_id)
        except ProductionRun.DoesNotExist:
            return Response({'detail': 'Production run not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            costing = CostingService.calculate_production_run_costing(run, request.user)
            return Response(ProductionRunCostingSerializer(costing).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# Import timezone
from django.utils import timezone