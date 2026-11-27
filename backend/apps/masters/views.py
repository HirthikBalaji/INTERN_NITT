# Masters app views
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from .models import (
    UnitOfMeasurement, ProductCategory, Product, ProductVariant,
    Customer, Supplier, RawMaterial, PackagingMaterial,
    PriceList, ProductPrice
)
from .serializers import (
    UnitOfMeasurementSerializer, ProductCategorySerializer,
    ProductSerializer, ProductVariantSerializer,
    CustomerSerializer, SupplierSerializer,
    RawMaterialSerializer, PackagingMaterialSerializer,
    PriceListSerializer, ProductPriceSerializer
)
from apps.core.permissions import (
    CustomerOperations, OwnerAdminWrite, ProductionOperations, PurchaseOperations
)


class UnitOfMeasurementViewSet(viewsets.ModelViewSet):
    queryset = UnitOfMeasurement.objects.all()
    serializer_class = UnitOfMeasurementSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'is_base']
    search_fields = ['code', 'name']
    ordering_fields = ['code', 'category']
    ordering = ['category', 'code']


class ProductCategoryViewSet(viewsets.ModelViewSet):
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['name']
    ordering = ['name']


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category', 'unit').prefetch_related('variants').all()
    serializer_class = ProductSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'is_active']
    search_fields = ['code', 'name', 'hsn_code']
    ordering_fields = ['code', 'name', 'created_at']
    ordering = ['code']


class ProductVariantViewSet(viewsets.ModelViewSet):
    queryset = ProductVariant.objects.select_related('product', 'unit').all()
    serializer_class = ProductVariantSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product', 'is_active']
    search_fields = ['code', 'name', 'product__code', 'product__name']
    ordering_fields = ['code', 'name', 'product__code']
    ordering = ['product__code', 'code']


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [CustomerOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['state', 'is_active']
    search_fields = ['code', 'name', 'gstin', 'city']
    ordering_fields = ['code', 'name', 'created_at']
    ordering = ['code']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_salesman():
            return self.queryset.filter(
                salesman_assignments__salesman=user,
                salesman_assignments__is_active=True,
            ).distinct()
        return super().get_queryset()

    @action(detail=True, methods=['get'])
    def outstanding(self, request, pk=None):
        customer = self.get_object()
        # Calculate from payments app
        from apps.payments.models import CustomerReceivable
        receivables = CustomerReceivable.objects.filter(customer=customer)
        total_outstanding = sum(r.outstanding_amount for r in receivables)
        return Response({'customer': customer.code, 'outstanding': total_outstanding})

    def perform_create(self, serializer):
        customer = serializer.save()
        if self.request.user.is_salesman():
            from apps.accounts.models import SalesmanCustomerAssignment
            SalesmanCustomerAssignment.objects.create(
                salesman=self.request.user,
                customer=customer,
                assigned_by=self.request.user,
            )


    def perform_update(self, serializer):
        if self.request.user.is_salesman():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Only factory admins can modify customers.')
        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.is_salesman():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Only factory admins can delete customers.')
        instance.delete()


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [PurchaseOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['state', 'is_active']
    search_fields = ['code', 'name', 'gstin', 'city']
    ordering_fields = ['code', 'name', 'created_at']
    ordering = ['code']


class RawMaterialViewSet(viewsets.ModelViewSet):
    queryset = RawMaterial.objects.select_related('unit').all()
    serializer_class = RawMaterialSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['code', 'name']
    ordering_fields = ['code', 'name', 'current_avg_cost']
    ordering = ['code']


class PackagingMaterialViewSet(viewsets.ModelViewSet):
    queryset = PackagingMaterial.objects.select_related('unit').all()
    serializer_class = PackagingMaterialSerializer
    permission_classes = [ProductionOperations]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['code', 'name']
    ordering_fields = ['code', 'name', 'current_avg_cost']
    ordering = ['code']


class PriceListViewSet(viewsets.ModelViewSet):
    queryset = PriceList.objects.prefetch_related('product_prices').all()
    serializer_class = PriceListSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active', 'is_default']
    search_fields = ['name']
    ordering_fields = ['name', 'effective_from']
    ordering = ['-effective_from', 'name']
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        price_list = self.get_object()
        with transaction.atomic():
            PriceList.objects.filter(is_default=True).exclude(pk=price_list.pk).update(is_default=False)
            price_list.is_default = True
            price_list.save(update_fields=['is_default'])
        return Response({'detail': 'Default price list updated.'})


class ProductPriceViewSet(viewsets.ModelViewSet):
    queryset = ProductPrice.objects.select_related('price_list', 'product_variant').all()
    serializer_class = ProductPriceSerializer
    permission_classes = [OwnerAdminWrite]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['price_list', 'product_variant']
    search_fields = ['price_list__name', 'product_variant__code', 'product_variant__name']
    ordering_fields = ['price']
    ordering = ['price_list', 'product_variant__code']