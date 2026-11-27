# Reports app views
from datetime import date

from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from .models import ReportDefinition, ReportExecution, ScheduledReport
from .serializers import (
    ReportDefinitionSerializer, ReportExecutionSerializer,
    ScheduledReportSerializer, ReportRequestSerializer
)
from .services import ReportService
from apps.core.permissions import OwnerAdminWrite, ReportGenerate, ReportReadOnly


class ReportDefinitionViewSet(viewsets.ModelViewSet):
    queryset = ReportDefinition.objects.select_related('created_by').all()
    serializer_class = ReportDefinitionSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['report_type', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['report_type', 'name']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class ReportExecutionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ReportExecution.objects.select_related('report_definition', 'executed_by').all()
    serializer_class = ReportExecutionSerializer
    permission_classes = [ReportReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'export_format']
    ordering = ['-started_at']


class ScheduledReportViewSet(viewsets.ModelViewSet):
    queryset = ScheduledReport.objects.select_related('report_definition', 'created_by').all()
    serializer_class = ScheduledReportSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['frequency', 'is_active']
    ordering = ['-created_at']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class ReportGeneratorViewSet(viewsets.ViewSet):
    """Dynamic report generation endpoint."""
    permission_classes = [ReportGenerate]
    serializer_class = ReportRequestSerializer

    @extend_schema(request=ReportRequestSerializer, responses={200: dict})
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate a report based on type and filters."""
        serializer = ReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        report_type = serializer.validated_data['report_type']
        from_date = serializer.validated_data.get('from_date')
        to_date = serializer.validated_data.get('to_date')
        period = serializer.validated_data.get('period')
        customer_id = serializer.validated_data.get('customer')
        product_id = serializer.validated_data.get('product')
        supplier_id = serializer.validated_data.get('supplier')
        location_id = serializer.validated_data.get('location')
        export_format = serializer.validated_data.get('export_format', 'JSON')
        
        # Get date range
        try:
            if from_date and to_date:
                date_from = from_date
                date_to = to_date
            else:
                date_from, date_to = ReportService.get_date_range(from_date, to_date, period)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate report data
        try:
            data = self._generate_report(
                report_type, date_from, date_to,
                customer_id, product_id, supplier_id, location_id
            )
        except Exception:
            import logging
            logger = logging.getLogger(__name__)
            logger.exception('Report generation failed for type %s', report_type)
            return Response(
                {'detail': 'Report generation failed. Please contact support with the request reference.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        
        # Export if requested
        if export_format == 'JSON':
            return Response({
                'report_type': report_type,
                'date_from': date_from,
                'date_to': date_to,
                'row_count': len(data),
                'data': data,
            })
        elif export_format == 'CSV':
            csv_data = ReportService.export_csv(data, f'{report_type}.csv')
            response = HttpResponse(csv_data, content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{report_type}_{date_from}_{date_to}.csv"'
            return response
        elif export_format == 'EXCEL':
            excel_data = ReportService.export_excel(data, f'{report_type}.xlsx', report_type)
            response = HttpResponse(
                excel_data,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{report_type}_{date_from}_{date_to}.xlsx"'
            return response
        elif export_format == 'PDF':
            # PDF generation would be implemented here
            return Response({'detail': 'PDF export not implemented yet.'}, status=status.HTTP_501_NOT_IMPLEMENTED)
        
        return Response({'detail': 'Invalid export format.'}, status=status.HTTP_400_BAD_REQUEST)
    
    def _generate_report(self, report_type, from_date, to_date, 
                         customer_id, product_id, supplier_id, location_id):
        """Route to appropriate report generator."""
        
        if report_type == 'SALES_REGISTER':
            return ReportService.sales_register(from_date, to_date, customer_id, product_id)
        elif report_type == 'CUSTOMER_SALES':
            return ReportService.customer_wise_sales(from_date, to_date, customer_id)
        elif report_type == 'PRODUCT_SALES':
            return ReportService.product_wise_sales(from_date, to_date, product_id)
        elif report_type == 'GST_OUTWARD':
            return ReportService.gst_outward_summary(from_date, to_date)
        elif report_type == 'PURCHASE_REGISTER':
            return ReportService.purchase_register(from_date, to_date, supplier_id)
        elif report_type == 'RAW_MATERIAL_STOCK':
            return ReportService.raw_material_stock(location_id)
        elif report_type == 'PACKAGING_STOCK':
            return ReportService.packaging_stock(location_id)
        elif report_type == 'FINISHED_GOODS_STOCK':
            return ReportService.finished_goods_stock(location_id)
        elif report_type == 'STOCK_LEDGER':
            return ReportService.stock_ledger(from_date, to_date, None, product_id, location_id)
        elif report_type == 'PRODUCTION_REGISTER':
            return ReportService.production_register(from_date, to_date, product_id)
        elif report_type == 'CONSUMPTION_VARIANCE':
            return ReportService.consumption_variance(from_date, to_date, product_id)
        elif report_type == 'YIELD_VARIANCE':
            return ReportService.yield_variance(from_date, to_date, product_id)
        elif report_type == 'WASTAGE_REPORT':
            return ReportService.wastage_report(from_date, to_date, product_id)
        elif report_type == 'PRODUCT_COSTING':
            return ReportService.product_costing_report()
        elif report_type == 'PAYMENTS_COLLECTIONS':
            return ReportService.payments_collections(from_date, to_date, customer_id)
        elif report_type == 'CUSTOMER_OUTSTANDING':
            return ReportService.customer_outstanding()
        elif report_type == 'RECEIVABLE_AGEING':
            return ReportService.receivable_ageing()
        else:
            raise ValueError(f'Unknown report type: {report_type}')
    
    @action(detail=False, methods=['get'])
    def types(self, request):
        """Get available report types."""
        from .models import ReportDefinition
        types = ReportDefinition.REPORT_TYPE_CHOICES
        return Response([
            {'value': t[0], 'label': t[1]}
            for t in types
        ])