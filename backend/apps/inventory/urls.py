# Inventory app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    StockLocationViewSet, BatchViewSet,
    InventoryItemViewSet, StockMovementViewSet,
    StockAdjustmentViewSet
)

router = DefaultRouter()
router.register(r'locations', StockLocationViewSet, basename='location')
router.register(r'batches', BatchViewSet, basename='batch')
router.register(r'items', InventoryItemViewSet, basename='inventory-item')
router.register(r'movements', StockMovementViewSet, basename='stock-movement')
router.register(r'adjustments', StockAdjustmentViewSet, basename='stock-adjustment')

urlpatterns = [
    path('', include(router.urls)),
]