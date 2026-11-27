# GST app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    GSTRateViewSet, GSTReturnViewSet, GSTReportViewSet
)

router = DefaultRouter()
router.register(r'rates', GSTRateViewSet, basename='gst-rate')
router.register(r'returns', GSTReturnViewSet, basename='gst-return')
router.register(r'reports', GSTReportViewSet, basename='gst-report')

urlpatterns = [
    path('', include(router.urls)),
]