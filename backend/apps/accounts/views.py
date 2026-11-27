# Accounts app views
from django.contrib.auth import authenticate
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, status, permissions
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.core.permissions import OwnerAdminWrite, UserManagement
from apps.core.permissions import RolePermission

from .models import Role, SalesmanCustomerAssignment
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    ChangePasswordSerializer, SalesmanCustomerAssignmentSerializer, LoginSerializer
)

User = get_user_model()


class SelfServicePasswordChange(RolePermission):
    """Any authenticated user may change *their own* password.

    The route is bound to :class:`UserViewSet`, whose class-level
    permission restricts account management to owner/admin.  This
    permission class overrides that for the self-service action so a
    salesman or supervisor can rotate their own credentials.
    """

    read_roles = ()
    write_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated)


class AuthViewSet(viewsets.ViewSet):
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer
    throttle_scope = 'auth'

    @extend_schema(request=LoginSerializer, responses={200: dict})
    @action(detail=False, methods=['post'], throttle_classes=[ScopedRateThrottle])
    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = authenticate(
            request,
            username=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )
        
        if not user:
            return Response(
                {'detail': 'Invalid credentials.'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_active:
            return Response(
                {'detail': 'Account is disabled.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Rotate the API token on every successful login so that a token
        # captured earlier cannot be replayed after a re-login.
        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        })
    
    @extend_schema(request=None, responses={200: dict})
    @action(detail=False, methods=['post'], throttle_classes=[ScopedRateThrottle])
    def logout(self, request):
        if request.auth:
            request.auth.delete()
        return Response({'detail': 'Logged out successfully.'})
    
    @extend_schema(request=None, responses={200: UserSerializer})
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        return Response(UserSerializer(request.user).data)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [UserManagement]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['date_joined', 'username', 'email']
    ordering = ['-date_joined']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        return UserSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin():
            return User.objects.all()
        elif user.is_supervisor():
            return User.objects.filter(role__in=[Role.PRODUCTION_SUPERVISOR, Role.SALESMAN])
        elif user.is_accountant():
            return User.objects.filter(role__in=[Role.ACCOUNTANT, Role.OWNER])
        return User.objects.filter(id=user.id)
    
    @extend_schema(request=ChangePasswordSerializer, responses={200: dict})
    @action(detail=False, methods=['post'], permission_classes=[SelfServicePasswordChange], throttle_classes=[ScopedRateThrottle])
    def change_password(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'old_password': 'Current password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        # Invalidate outstanding API tokens after a password change.
        Token.objects.filter(user=user).delete()
        # The caller loses the session it authenticated with, so return a
        # freshly minted token instead of forcing an immediate re-login.
        token = Token.objects.create(user=user)
        return Response({
            'detail': 'Password changed successfully.',
            'token': token.key,
        })


class SalesmanCustomerAssignmentViewSet(viewsets.ModelViewSet):
    queryset = SalesmanCustomerAssignment.objects.select_related(
        'salesman', 'customer', 'assigned_by'
    ).all()
    serializer_class = SalesmanCustomerAssignmentSerializer
    permission_classes = [OwnerAdminWrite]
    filterset_fields = ['salesman', 'customer', 'is_active']
    search_fields = ['salesman__username', 'customer__name']
    ordering = ['-assigned_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_owner() or user.is_admin():
            return self.queryset
        elif user.is_salesman():
            return self.queryset.filter(salesman=user)
        return self.queryset.none()
    
    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)