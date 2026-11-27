# Production app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum
from decimal import Decimal
from .models import (
    BillOfMaterials, BOMItem, ProductionRun,
    ProductionMaterialIssue, ProductionOutput, ProductionWaste
)
from .serializers import (
    BillOfMaterialsSerializer, BOMCreateSerializer,
    ProductionMaterialIssueSerializer,
    ProductionOutputSerializer, ProductionWasteSerializer,
    ProductionRunSerializer, ProductionRunCreateSerializer,
    MaterialIssueCreateSerializer, OutputRecordSerializer,
    VarianceReportSerializer
)
from .services import ProductionService
from apps.inventory.models import StockLocation
from apps.core.permissions import ProductionOperations


class BillOfMaterialsViewSet(viewsets.ModelViewSet):
    queryset = BillOfMaterials.objects.select_related(
        'product_variant', 'batch_unit', 'created_by', 'approved_by'
    ).prefetch_related('items__raw_material', 'items__packaging_material', 'items__unit').all()
    serializer_class = BillOfMaterialsSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product_variant', 'is_active']
    search_fields = ['product_variant__code', 'product_variant__name']
    ordering_fields = ['version', 'effective_from']
    ordering = ['product_variant', '-version']
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return BOMCreateSerializer
        return BillOfMaterialsSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a BOM."""
        bom = self.get_object()
        if bom.approved_by:
            return Response({'detail': 'BOM already approved.'}, status=status.HTTP_400_BAD_REQUEST)
        
        bom.approved_by = request.user
        from django.utils import timezone
        bom.approved_at = timezone.now()
        bom.save()
        return Response({'detail': 'BOM approved successfully.'})
    
    @action(detail=True, methods=['get'])
    def requirements(self, request, pk=None):
        """Calculate material requirements for a given quantity."""
        bom = self.get_object()
        quantity = request.query_params.get('quantity')
        
        if not quantity:
            return Response({'detail': 'quantity parameter required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            qty = Decimal(quantity)
        except:
            return Response({'detail': 'Invalid quantity.'}, status=status.HTTP_400_BAD_REQUEST)
        
        requirements = ProductionService.calculate_bom_requirements(bom, qty)
        
        return Response([
            {
                'item_type': r['item_type'],
                'material_code': r['material'].code,
                'material_name': r['material'].name,
                'standard_quantity': r['standard_quantity'],
                'unit': r['unit'].code,
            }
            for r in requirements
        ])
    
    @action(detail=True, methods=['get'])
    def check_availability(self, request, pk=None):
        """Check material availability for production."""
        bom = self.get_object()
        quantity = request.query_params.get('quantity')
        location_id = request.query_params.get('location')
        
        if not quantity or not location_id:
            return Response(
                {'detail': 'quantity and location parameters required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            qty = Decimal(quantity)
        except:
            return Response({'detail': 'Invalid quantity.'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            location = StockLocation.objects.get(id=location_id)
        except StockLocation.DoesNotExist:
            return Response({'detail': 'Location not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        requirements = ProductionService.calculate_bom_requirements(bom, qty)
        availability = ProductionService.check_material_availability(requirements, location)
        
        return Response(availability)


class ProductionRunViewSet(viewsets.ModelViewSet):
    queryset = ProductionRun.objects.select_related(
        'product_variant', 'bom', 'created_by', 'supervisor', 'approved_by'
    ).prefetch_related(
        'material_issues__raw_material', 'material_issues__packaging_material',
        'material_issues__unit', 'material_issues__batch',
        'output_record', 'waste_records__raw_material',
        'waste_records__packaging_material', 'waste_records__product_variant',
        'waste_records__unit'
    ).all()
    serializer_class = ProductionRunSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'product_variant', 'supervisor']
    search_fields = ['run_number', 'product_variant__code', 'product_variant__name']
    ordering_fields = ['planned_date', 'created_at', 'status']
    ordering = ['-planned_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ProductionRunCreateSerializer
        return ProductionRunSerializer
    
    def perform_create(self, serializer):
        # The serializer creates the run; the service creates its BOM issue lines
        # in the same transaction so duplicate runs are impossible.
        from django.db import transaction
        with transaction.atomic():
            run = serializer.save(created_by=self.request.user)
            location = StockLocation.objects.first()
            if not location:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({'detail': 'No stock location is configured.'})
            ProductionService.create_material_issue_lines(run, self.request.user)
    
    def perform_update(self, serializer):
        if serializer.instance.status == 'COMPLETED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Completed production runs are immutable.'})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status == 'COMPLETED':
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'Completed production runs cannot be deleted.'})
        instance.delete()

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Start a production run."""
        run = self.get_object()
        if run.status != 'PLANNED':
            return Response({'detail': 'Run must be in PLANNED status.'}, status=status.HTTP_400_BAD_REQUEST)
        
        run.status = 'IN_PROGRESS'
        run.actual_start_date = timezone.now()
        run.save()
        return Response({'detail': 'Production run started.'})
    
    @action(detail=True, methods=['post'])
    def issue_materials(self, request, pk=None):
        """Issue materials for production."""
        run = self.get_object()
        if run.status not in ['PLANNED', 'IN_PROGRESS']:
            return Response({'detail': 'Cannot issue materials for this run status.'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = MaterialIssueCreateSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        
        location_id = request.data.get('location')
        try:
            location = StockLocation.objects.get(id=location_id)
        except StockLocation.DoesNotExist:
            return Response({'detail': 'Location not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            movements = ProductionService.issue_materials(
                run, serializer.validated_data, location, request.user
            )
            return Response({
                'detail': 'Materials issued successfully.',
                'movements': len(movements)
            })
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def record_output(self, request, pk=None):
        """Record production output."""
        run = self.get_object()
        if run.status != 'IN_PROGRESS':
            return Response({'detail': 'Can only record output for IN_PROGRESS runs.'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = OutputRecordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        location_id = request.data.get('location')
        try:
            location = StockLocation.objects.get(id=location_id)
        except StockLocation.DoesNotExist:
            return Response({'detail': 'Location not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            output = ProductionService.record_output(
                run, serializer.validated_data, location, request.user
            )
            return Response(ProductionOutputSerializer(output).data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def calculate_cost(self, request, pk=None):
        """Calculate production cost."""
        run = self.get_object()
        if run.status != 'COMPLETED':
            return Response({'detail': 'Can only calculate cost for COMPLETED runs.'}, status=status.HTTP_400_BAD_REQUEST)
        
        costing = ProductionService.calculate_production_cost(run)
        return Response(costing)
    
    @action(detail=True, methods=['get'])
    def variance_report(self, request, pk=None):
        """Get variance report for production run."""
        run = self.get_object()
        report = ProductionService.get_production_variance_report(run)
        return Response(report)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a production run."""
        run = self.get_object()
        if run.status in ['COMPLETED', 'CANCELLED']:
            return Response({'detail': f'Cannot cancel {run.get_status_display()} run.'}, status=status.HTTP_400_BAD_REQUEST)
        
        run.status = 'CANCELLED'
        run.save()
        return Response({'detail': 'Production run cancelled.'})


class ProductionMaterialIssueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProductionMaterialIssue.objects.select_related(
        'production_run', 'raw_material', 'packaging_material', 'unit', 'bom_item', 'issued_by', 'batch'
    ).all()
    serializer_class = ProductionMaterialIssueSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['production_run', 'item_type']
    ordering = ['production_run', 'item_type']


class ProductionOutputViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProductionOutput.objects.select_related(
        'production_run', 'recorded_by'
    ).all()
    serializer_class = ProductionOutputSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['production_run']
    ordering = ['-recorded_at']


class ProductionWasteViewSet(viewsets.ModelViewSet):
    queryset = ProductionWaste.objects.select_related(
        'production_run', 'raw_material', 'packaging_material', 
        'product_variant', 'unit', 'recorded_by'
    ).all()
    serializer_class = ProductionWasteSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['production_run', 'waste_type']
    ordering = ['-recorded_at']
    
    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


# Import timezone at top
from django.utils import timezone