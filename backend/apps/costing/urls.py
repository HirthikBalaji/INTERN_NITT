# Costing app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProductCostingViewSet, ProductionRunCostingViewSet
)

router = DefaultRouter()
router.register(r'products', ProductCostingViewSet, basename='product-costing')
router.register(r'runs', ProductionRunCostingViewSet, basename='run-costing')

urlpatterns = [
    path('', include(router.urls)),
]