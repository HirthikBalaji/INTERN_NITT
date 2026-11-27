"""Reusable API authorization primitives.

The backend is the authorization boundary. Frontend route guards improve UX but
never grant access that these classes do not permit.
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class RolePermission(BasePermission):
    """Allow authenticated users to read from ``read_roles`` and write to ``write_roles``."""

    read_roles = ()
    write_roles = ()

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True

        if request.method in SAFE_METHODS:
            return not self.read_roles or user.role in self.read_roles
        return bool(self.write_roles) and user.role in self.write_roles


class AnyAuthenticatedReadOnly(RolePermission):
    """Any authenticated user may read; nobody may write."""

    read_roles = ()
    write_roles = ()


class OwnerAdminWrite(RolePermission):
    """Owner/admin write access; reads are limited by each viewset queryset."""

    read_roles = ()
    write_roles = ('OWNER', 'FACTORY_ADMIN')


class UserManagement(RolePermission):
    """Only owner/admin may read or manage user accounts."""

    read_roles = ('OWNER', 'FACTORY_ADMIN')
    write_roles = ('OWNER', 'FACTORY_ADMIN')

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        # ``UserViewSet`` also hosts the self-service password change
        # action; that action must stay available to every signed-in user.
        if getattr(view, 'action', None) == 'change_password':
            return True
        return super().has_permission(request, view)


class AccountingReadOnly(RolePermission):
    """Financial/inventory data is read-only for accountants."""

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ()


class SalesOperations(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT', 'SALESMAN')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'SALESMAN')


class ProductionOperations(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT', 'PRODUCTION_SUPERVISOR')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR')


class PurchaseOperations(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT', 'PRODUCTION_SUPERVISOR')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR')


class AccountingOperations(RolePermission):
    """Owner/admin may post accounting documents; accountants remain read-only."""

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ('OWNER', 'FACTORY_ADMIN')


class ReportReadOnly(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ()


class OwnerAdminAccountingOperations(RolePermission):
    """Accounting documents that may only be maintained by owner/admin.

    Accountants keep read-only access as required by the documented role
    matrix, so this intentionally excludes ``ACCOUNTANT`` from writes.
    """

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ('OWNER', 'FACTORY_ADMIN')


class AuditReadOnly(RolePermission):
    """Audit trails are immutable and readable by audit stakeholders only."""

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ()


class AuditFilterAccess(RolePermission):
    """Read-only audit search endpoint (POST is a query, not a mutation)."""

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')


class CustomerOperations(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT', 'SALESMAN')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'SALESMAN')


class ReportGenerate(RolePermission):
    """Report generation only reads business data and records an execution."""

    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT')


class CostingOperations(RolePermission):
    read_roles = ('OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT', 'PRODUCTION_SUPERVISOR')
    write_roles = ('OWNER', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR')
