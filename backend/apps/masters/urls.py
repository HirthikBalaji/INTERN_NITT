# Masters app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UnitOfMeasurementViewSet, ProductCategoryViewSet,
    ProductViewSet, ProductVariantViewSet,
    CustomerViewSet, SupplierViewSet,
    RawMaterialViewSet, PackagingMaterialViewSet,
    PriceListViewSet, ProductPriceViewSet
)

router = DefaultRouter()
router.register(r'units', UnitOfMeasurementViewSet, basename='unit')
router.register(r'categories', ProductCategoryViewSet, basename='category')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'variants', ProductVariantViewSet, basename='variant')
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'suppliers', SupplierViewSet, basename='supplier')
router.register(r'raw-materials', RawMaterialViewSet, basename='raw-material')
router.register(r'packaging-materials', PackagingMaterialViewSet, basename='packaging-material')
router.register(r'price-lists', PriceListViewSet, basename='price-list')
router.register(r'prices', ProductPriceViewSet, basename='product-price')

urlpatterns = [
    path('', include(router.urls)),
]