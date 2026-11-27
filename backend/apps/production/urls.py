# Production app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BillOfMaterialsViewSet, ProductionRunViewSet,
    ProductionMaterialIssueViewSet, ProductionOutputViewSet,
    ProductionWasteViewSet
)

router = DefaultRouter()
router.register(r'boms', BillOfMaterialsViewSet, basename='bom')
router.register(r'runs', ProductionRunViewSet, basename='production-run')
router.register(r'material-issues', ProductionMaterialIssueViewSet, basename='material-issue')
router.register(r'outputs', ProductionOutputViewSet, basename='production-output')
router.register(r'waste', ProductionWasteViewSet, basename='production-waste')

urlpatterns = [
    path('', include(router.urls)),
]