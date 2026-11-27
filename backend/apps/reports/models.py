# Reports app models
from django.db import models
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User


class ReportDefinition(models.Model):
    """Saved report definitions."""
    REPORT_TYPE_CHOICES = [
        ('SALES_REGISTER', 'Sales Register'),
        ('CUSTOMER_SALES', 'Customer-wise Sales'),
        ('PRODUCT_SALES', 'Product-wise Sales'),
        ('GST_OUTWARD', 'GST Outward Supplies Summary'),
        ('PURCHASE_REGISTER', 'Purchase Register'),
        ('RAW_MATERIAL_STOCK', 'Raw Material Stock Summary'),
        ('PACKAGING_STOCK', 'Packaging Stock Summary'),
        ('FINISHED_GOODS_STOCK', 'Finished Goods Stock Summary'),
        ('STOCK_LEDGER', 'Detailed Stock Ledger'),
        ('PRODUCTION_REGISTER', 'Production Register'),
        ('CONSUMPTION_VARIANCE', 'Planned vs Actual Consumption'),
        ('YIELD_VARIANCE', 'Yield Variance Report'),
        ('WASTAGE_REPORT', 'Wastage Report'),
        ('PRODUCT_COSTING', 'Product Costing Report'),
        ('PAYMENTS_COLLECTIONS', 'Payments and Collections'),
        ('CUSTOMER_OUTSTANDING', 'Customer Outstanding'),
        ('RECEIVABLE_AGEING', 'Receivable Ageing'),
    ]
    
    name = models.CharField(max_length=100)
    report_type = models.CharField(max_length=30, choices=REPORT_TYPE_CHOICES)
    description = models.TextField(blank=True)
    
    # Default filters
    default_filters = models.JSONField(default=dict)
    
    # Columns to display
    columns = models.JSONField(default=list)
    
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_reports'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'reports_report_definition'
        verbose_name = 'Report Definition'
        verbose_name_plural = 'Report Definitions'
    
    def __str__(self):
        return f"{self.name} ({self.get_report_type_display()})"


class ReportExecution(models.Model):
    """Report execution history."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('RUNNING', 'Running'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    EXPORT_FORMAT_CHOICES = [
        ('JSON', 'JSON'),
        ('CSV', 'CSV'),
        ('EXCEL', 'Excel'),
        ('PDF', 'PDF'),
    ]
    
    report_definition = models.ForeignKey(
        ReportDefinition,
        on_delete=models.PROTECT,
        related_name='executions'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    filters = models.JSONField(default=dict)
    export_format = models.CharField(max_length=10, choices=EXPORT_FORMAT_CHOICES, default='JSON')
    
    # Results
    row_count = models.PositiveIntegerField(default=0)
    file_path = models.CharField(max_length=500, blank=True)
    error_message = models.TextField(blank=True)
    
    executed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='executed_reports'
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'reports_report_execution'
        verbose_name = 'Report Execution'
        verbose_name_plural = 'Report Executions'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.report_definition.name} - {self.get_status_display()}"


class ScheduledReport(models.Model):
    """Scheduled report generation."""
    FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
    ]
    
    report_definition = models.ForeignKey(
        ReportDefinition,
        on_delete=models.CASCADE,
        related_name='schedules'
    )
    name = models.CharField(max_length=100)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    day_of_week = models.PositiveIntegerField(null=True, blank=True)  # 0=Monday
    day_of_month = models.PositiveIntegerField(null=True, blank=True)
    time = models.TimeField()
    export_format = models.CharField(max_length=10, choices=ReportExecution.EXPORT_FORMAT_CHOICES)
    recipients = models.JSONField(default=list)  # List of email addresses
    is_active = models.BooleanField(default=True)
    last_run = models.DateTimeField(null=True, blank=True)
    next_run = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_scheduled_reports'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'reports_scheduled_report'
        verbose_name = 'Scheduled Report'
        verbose_name_plural = 'Scheduled Reports'
    
    def __str__(self):
        return f"{self.name} ({self.get_frequency_display()})"