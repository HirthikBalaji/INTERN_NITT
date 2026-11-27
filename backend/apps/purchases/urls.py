# Purchases app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PurchaseOrderViewSet, PurchaseReceiptViewSet
)

router = DefaultRouter()
router.register(r'orders', PurchaseOrderViewSet, basename='purchase-order')
router.register(r'receipts', PurchaseReceiptViewSet, basename='purchase-receipt')

urlpatterns = [
    path('', include(router.urls)),
]