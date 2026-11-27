# GST app views
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.permissions import AccountingOperations, AccountingReadOnly, OwnerAdminAccountingOperations

from .models import GSTRate, GSTReturn
from .serializers import GSTRateSerializer, GSTReturnSerializer, GSTR1Serializer, GSTR3BSerializer
from .services import GSTService


class GSTRateViewSet(viewsets.ModelViewSet):
    queryset = GSTRate.objects.all()
    serializer_class = GSTRateSerializer
    permission_classes = [AccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['hsn_code', 'description']
    ordering = ['hsn_code']


class GSTReturnViewSet(viewsets.ModelViewSet):
    queryset = GSTReturn.objects.select_related('filed_by').all()
    serializer_class = GSTReturnSerializer
    permission_classes = [OwnerAdminAccountingOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['return_type', 'financial_year', 'status']
    ordering = ['-financial_year', '-period']
    
    @action(detail=True, methods=['post'])
    def file(self, request, pk=None):
        """Mark return as filed."""
        gst_return = self.get_object()
        if gst_return.status == 'FILED':
            return Response({'detail': 'Return already filed.'}, status=status.HTTP_400_BAD_REQUEST)

        if not (request.user.is_admin() or request.user.is_owner()):
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

        gst_return.status = 'FILED'
        gst_return.filed_at = timezone.now()
        gst_return.filed_by = request.user
        gst_return.acknowledgment_number = request.data.get('acknowledgment_number', '')
        gst_return.save()
        return Response({'detail': 'Return marked as filed.'})


class GSTReportViewSet(viewsets.ViewSet):
    """GST reports viewset."""
    permission_classes = [AccountingReadOnly]
    
    @extend_schema(request=None, responses={200: GSTR1Serializer})
    @action(detail=False, methods=['get'])
    def gstr1(self, request):
        """Get GSTR-1 data."""
        financial_year = request.query_params.get('financial_year')
        period = request.query_params.get('period')
        
        if not financial_year:
            return Response({'detail': 'financial_year parameter required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        data = GSTService.get_gstr1_data(financial_year, period)
        return Response(data)
    
    @extend_schema(request=None, responses={200: GSTR3BSerializer})
    @action(detail=False, methods=['get'])
    def gstr3b(self, request):
        """Get GSTR-3B data."""
        financial_year = request.query_params.get('financial_year')
        period = request.query_params.get('period')
        
        if not financial_year or not period:
            return Response({'detail': 'financial_year and period parameters required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        data = GSTService.get_gstr3b_data(financial_year, period)
        return Response(data)
    
    @extend_schema(request=None, responses={200: dict})
    @action(detail=False, methods=['get'])
    def outward_summary(self, request):
        """Get outward supplies summary."""
        financial_year = request.query_params.get('financial_year')
        period = request.query_params.get('period')

        if not financial_year:
            return Response({'detail': 'financial_year parameter required.'}, status=status.HTTP_400_BAD_REQUEST)

        data = GSTService.get_gstr1_data(financial_year, period)
        return Response(data['summary'])
    
    @extend_schema(request=None, responses={200: dict})
    @action(detail=False, methods=['get'])
    def inward_summary(self, request):
        """Get inward supplies summary."""
        financial_year = request.query_params.get('financial_year')
        period = request.query_params.get('period')
        
        if not financial_year or not period:
            return Response({'detail': 'financial_year and period parameters required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        data = GSTService.get_gstr3b_data(financial_year, period)
        return Response(data['inward'])


# Import timezone
from django.utils import timezone