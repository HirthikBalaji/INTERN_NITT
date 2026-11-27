# Accounts app models
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Role(models.TextChoices):
    SALESMAN = 'SALESMAN', 'Salesman'
    FACTORY_ADMIN = 'FACTORY_ADMIN', 'Factory Admin'
    PRODUCTION_SUPERVISOR = 'PRODUCTION_SUPERVISOR', 'Production Supervisor'
    ACCOUNTANT = 'ACCOUNTANT', 'Accountant / Auditor'
    OWNER = 'OWNER', 'Owner'


class User(AbstractUser):
    """Extended user model with role-based access control."""
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, blank=True)
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.SALESMAN)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    class Meta:
        db_table = 'accounts_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
    
    def has_role(self, *roles):
        return self.role in roles
    
    def is_salesman(self):
        return self.role == Role.SALESMAN
    
    def is_admin(self):
        return self.role == Role.FACTORY_ADMIN
    
    def is_supervisor(self):
        return self.role == Role.PRODUCTION_SUPERVISOR
    
    def is_accountant(self):
        return self.role == Role.ACCOUNTANT
    
    def is_owner(self):
        return self.role == Role.OWNER


class SalesmanCustomerAssignment(models.Model):
    """Assign customers to salesmen for data isolation."""
    salesman = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='customer_assignments',
        limit_choices_to={'role': Role.SALESMAN}
    )
    customer = models.ForeignKey(
        'masters.Customer',
        on_delete=models.CASCADE,
        related_name='salesman_assignments'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assignments_made'
    )
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'accounts_salesman_customer_assignment'
        unique_together = ['salesman', 'customer']
        verbose_name = 'Salesman Customer Assignment'
        verbose_name_plural = 'Salesman Customer Assignments'
    
    def __str__(self):
        return f"{self.salesman} -> {self.customer}"