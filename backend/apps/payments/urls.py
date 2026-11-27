# Payments app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PaymentViewSet, CustomerReceivableViewSet,
    ExpenseViewSet, CostAllocationViewSet
)

router = DefaultRouter()
router.register(r'payments', PaymentViewSet, basename='payment')
router.register(r'receivables', CustomerReceivableViewSet, basename='receivable')
router.register(r'expenses', ExpenseViewSet, basename='expense')
router.register(r'cost-allocations', CostAllocationViewSet, basename='cost-allocation')

urlpatterns = [
    path('', include(router.urls)),
]