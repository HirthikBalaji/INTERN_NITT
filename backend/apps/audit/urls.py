# Audit app URLs
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AuditLogViewSet, BusinessEventViewSet, DocumentRevisionViewSet
)

router = DefaultRouter()
router.register(r'logs', AuditLogViewSet, basename='audit-log')
router.register(r'events', BusinessEventViewSet, basename='business-event')
router.register(r'revisions', DocumentRevisionViewSet, basename='document-revision')

urlpatterns = [
    path('', include(router.urls)),
]