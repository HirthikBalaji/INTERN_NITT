# Audit app models
from django.db import models
from django.utils import timezone
from apps.accounts.models import User


class AuditLog(models.Model):
    """Comprehensive audit trail for all business operations."""
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('APPROVE', 'Approve'),
        ('REJECT', 'Reject'),
        ('POST', 'Post'),
        ('CANCEL', 'Cancel'),
        ('REVERSE', 'Reverse'),
        ('ALLOCATE', 'Allocate'),
        ('ADJUST', 'Adjust'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('EXPORT', 'Export'),
        ('PRINT', 'Print'),
    ]
    
    ENTITY_TYPE_CHOICES = [
        ('USER', 'User'),
        ('CUSTOMER', 'Customer'),
        ('SUPPLIER', 'Supplier'),
        ('PRODUCT', 'Product'),
        ('PRODUCT_VARIANT', 'Product Variant'),
        ('RAW_MATERIAL', 'Raw Material'),
        ('PACKAGING_MATERIAL', 'Packaging Material'),
        ('BOM', 'Bill of Materials'),
        ('SALES_ORDER', 'Sales Order'),
        ('INVOICE', 'Invoice'),
        ('DISPATCH', 'Dispatch'),
        ('SALES_RETURN', 'Sales Return'),
        ('PURCHASE_ORDER', 'Purchase Order'),
        ('PURCHASE_RECEIPT', 'Purchase Receipt'),
        ('PRODUCTION_RUN', 'Production Run'),
        ('STOCK_MOVEMENT', 'Stock Movement'),
        ('STOCK_ADJUSTMENT', 'Stock Adjustment'),
        ('PAYMENT', 'Payment'),
        ('PAYMENT_ALLOCATION', 'Payment Allocation'),
        ('EXPENSE', 'Expense'),
        ('COST_ALLOCATION', 'Cost Allocation'),
    ]
    
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, db_index=True)
    entity_type = models.CharField(max_length=30, choices=ENTITY_TYPE_CHOICES, db_index=True)
    entity_id = models.PositiveIntegerField(db_index=True)
    entity_repr = models.CharField(max_length=200)  # Human-readable representation
    
    # Changes
    previous_values = models.JSONField(default=dict, blank=True)
    new_values = models.JSONField(default=dict, blank=True)
    changed_fields = models.JSONField(default=list, blank=True)
    
    # Context
    source_document_type = models.CharField(max_length=50, blank=True)
    source_document_id = models.PositiveIntegerField(null=True, blank=True)
    source_document_ref = models.CharField(max_length=100, blank=True)
    reason = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = 'audit_audit_log'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['entity_type', 'entity_id', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.user} - {self.action} - {self.entity_type} #{self.entity_id}"


class BusinessEvent(models.Model):
    """High-level business events for timeline views."""
    EVENT_TYPE_CHOICES = [
        ('ORDER_RECEIVED', 'Order Received'),
        ('ORDER_APPROVED', 'Order Approved'),
        ('ORDER_REJECTED', 'Order Rejected'),
        ('INVOICE_GENERATED', 'Invoice Generated'),
        ('INVOICE_POSTED', 'Invoice Posted'),
        ('DISPATCH_CREATED', 'Dispatch Created'),
        ('PAYMENT_RECEIVED', 'Payment Received'),
        ('PURCHASE_RECEIVED', 'Purchase Received'),
        ('PRODUCTION_STARTED', 'Production Started'),
        ('PRODUCTION_COMPLETED', 'Production Completed'),
        ('STOCK_LOW', 'Stock Low Alert'),
        ('VARIANCE_EXCEEDED', 'Variance Exceeded Tolerance'),
    ]
    
    SEVERITY_CHOICES = [
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('CRITICAL', 'Critical'),
    ]
    
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPE_CHOICES, db_index=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='INFO')
    
    # Related entities
    entity_type = models.CharField(max_length=30, blank=True)
    entity_id = models.PositiveIntegerField(null=True, blank=True)
    entity_repr = models.CharField(max_length=200)
    
    # Details
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Responsibility
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='business_events'
    )
    
    # Links
    related_audit_logs = models.ManyToManyField(
        AuditLog,
        blank=True,
        related_name='business_events'
    )
    
    class Meta:
        db_table = 'audit_business_event'
        verbose_name = 'Business Event'
        verbose_name_plural = 'Business Events'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_type', '-timestamp']),
            models.Index(fields=['severity', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.get_event_type_display()} - {self.title}"


class DocumentRevision(models.Model):
    """Track document revisions for critical documents."""
    DOCUMENT_TYPE_CHOICES = [
        ('BOM', 'Bill of Materials'),
        ('PRICE_LIST', 'Price List'),
        ('CUSTOMER_CREDIT', 'Customer Credit Limit'),
        ('PAYMENT_TERMS', 'Payment Terms'),
    ]
    
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES)
    document_id = models.PositiveIntegerField()
    document_repr = models.CharField(max_length=200)
    
    revision_number = models.PositiveIntegerField()
    revised_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='document_revisions'
    )
    revised_at = models.DateTimeField(auto_now_add=True)
    
    # Snapshot of document at this revision
    snapshot = models.JSONField()
    
    # Change summary
    change_summary = models.TextField(blank=True)
    
    class Meta:
        db_table = 'audit_document_revision'
        unique_together = ['document_type', 'document_id', 'revision_number']
        verbose_name = 'Document Revision'
        verbose_name_plural = 'Document Revisions'
        ordering = ['-revised_at']
    
    def __str__(self):
        return f"{self.document_type} #{self.document_id} v{self.revision_number}"