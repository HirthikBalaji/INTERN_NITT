# Sales app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SalesOrderViewSet, InvoiceViewSet,
    DispatchViewSet, SalesReturnViewSet
)

router = DefaultRouter()
router.register(r'orders', SalesOrderViewSet, basename='sales-order')
router.register(r'invoices', InvoiceViewSet, basename='invoice')
router.register(r'dispatches', DispatchViewSet, basename='dispatch')
router.register(r'returns', SalesReturnViewSet, basename='sales-return')

urlpatterns = [
    path('', include(router.urls)),
]