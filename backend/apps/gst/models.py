# GST app models
from django.db import models
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User


class GSTRate(models.Model):
    """GST rate master."""
    hsn_code = models.CharField(max_length=20, unique=True)
    description = models.CharField(max_length=200)
    cgst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    sgst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    igst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    class Meta:
        db_table = 'gst_gst_rate'
        verbose_name = 'GST Rate'
        verbose_name_plural = 'GST Rates'
    
    def __str__(self):
        return f"{self.hsn_code} - {self.description} (CGST: {self.cgst_rate}%, SGST: {self.sgst_rate}%, IGST: {self.igst_rate}%)"


class GSTReturn(models.Model):
    """GST return filing records."""
    RETURN_TYPE_CHOICES = [
        ('GSTR1', 'GSTR-1'),
        ('GSTR3B', 'GSTR-3B'),
    ]
    
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('FILED', 'Filed'),
        ('ERROR', 'Error'),
    ]
    
    return_type = models.CharField(max_length=10, choices=RETURN_TYPE_CHOICES)
    financial_year = models.CharField(max_length=9)
    period = models.CharField(max_length=20)  # e.g., "2024-01", "2024-Q1"
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    
    # Data
    data = models.JSONField(default=dict)
    
    # Filing
    filed_at = models.DateTimeField(null=True, blank=True)
    filed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='filed_gst_returns'
    )
    acknowledgment_number = models.CharField(max_length=50, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'gst_gst_return'
        unique_together = ['return_type', 'financial_year', 'period']
        verbose_name = 'GST Return'
        verbose_name_plural = 'GST Returns'
    
    def __str__(self):
        return f"{self.return_type} - {self.financial_year} {self.period} ({self.get_status_display()})"