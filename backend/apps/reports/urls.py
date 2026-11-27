# Reports app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ReportDefinitionViewSet, ReportExecutionViewSet,
    ScheduledReportViewSet, ReportGeneratorViewSet
)

router = DefaultRouter()
router.register(r'definitions', ReportDefinitionViewSet, basename='report-definition')
router.register(r'executions', ReportExecutionViewSet, basename='report-execution')
router.register(r'scheduled', ScheduledReportViewSet, basename='scheduled-report')
router.register(r'generate', ReportGeneratorViewSet, basename='report-generate')

urlpatterns = [
    path('', include(router.urls)),
]