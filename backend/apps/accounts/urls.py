# Accounts app URLs
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AuthViewSet, SalesmanCustomerAssignmentViewSet, UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'assignments', SalesmanCustomerAssignmentViewSet, basename='assignment')

urlpatterns = [
    path('login/', AuthViewSet.as_view({'post': 'login'}), name='login'),
    path('logout/', AuthViewSet.as_view({'post': 'logout'}), name='logout'),
    path('me/', AuthViewSet.as_view({'get': 'me'}), name='me'),
    path('change-password/', UserViewSet.as_view({'post': 'change_password'}), name='change-password'),
    path('', include(router.urls)),
]
