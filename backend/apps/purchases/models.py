# Purchases app models
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.masters.models import Supplier, RawMaterial, PackagingMaterial, UnitOfMeasurement


class PurchaseOrder(models.Model):
    """Purchase orders to suppliers."""
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('SENT', 'Sent'),
        ('CONFIRMED', 'Confirmed'),
        ('PARTIALLY_RECEIVED', 'Partially Received'),
        ('RECEIVED', 'Received'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    order_number = models.CharField(max_length=50, unique=True)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchase_orders'
    )
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='DRAFT')
    order_date = models.DateField(default=timezone.now)
    expected_date = models.DateField(null=True, blank=True)
    
    # Financial
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Metadata
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_purchase_orders'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_purchase_orders'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'purchases_purchase_order'
        verbose_name = 'Purchase Order'
        verbose_name_plural = 'Purchase Orders'
        ordering = ['-order_date', '-created_at']
    
    def __str__(self):
        return f"{self.order_number} - {self.supplier.name} ({self.get_status_display()})"
    
    def calculate_totals(self):
        items = self.items.all()
        self.subtotal = sum(item.taxable_amount for item in items)
        self.tax_amount = sum(item.tax_amount for item in items)
        self.total_amount = self.subtotal + self.tax_amount
        self.save(update_fields=['subtotal', 'tax_amount', 'total_amount'])


class PurchaseOrderItem(models.Model):
    """Line items for purchase orders."""
    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='items'
    )
    item_type = models.CharField(max_length=20, choices=[
        ('RAW_MATERIAL', 'Raw Material'),
        ('PACKAGING_MATERIAL', 'Packaging Material'),
    ])
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='purchase_order_items'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='purchase_order_items'
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=4, validators=[MinValueValidator(Decimal('0.0001'))])
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_price = models.DecimalField(max_digits=12, decimal_places=4)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    
    class Meta:
        db_table = 'purchases_purchase_order_item'
        verbose_name = 'Purchase Order Item'
        verbose_name_plural = 'Purchase Order Items'
        ordering = ['order', 'id']
    
    def __str__(self):
        item = self.raw_material or self.packaging_material
        return f"{self.order.order_number} - {item} x {self.quantity}"
    
    @property
    def discount_amount(self):
        return (self.quantity * self.unit_price * self.discount_percent) / 100
    
    @property
    def taxable_amount(self):
        return (self.quantity * self.unit_price) - self.discount_amount
    
    @property
    def tax_amount(self):
        return (self.taxable_amount * self.gst_rate) / 100
    
    @property
    def line_total(self):
        return self.taxable_amount + self.tax_amount


class PurchaseReceipt(models.Model):
    """Purchase receipts (goods received)."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('POSTED', 'Posted'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    receipt_number = models.CharField(max_length=50, unique=True, blank=True)
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='receipts'
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchase_receipts'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    receipt_date = models.DateField(default=timezone.now)
    supplier_invoice_number = models.CharField(max_length=100, blank=True)
    supplier_invoice_date = models.DateField(null=True, blank=True)
    
    # Financial
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Responsibility
    received_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='received_purchases'
    )
    verified_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='verified_purchases'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'purchases_purchase_receipt'
        verbose_name = 'Purchase Receipt'
        verbose_name_plural = 'Purchase Receipts'
        ordering = ['-receipt_date', '-created_at']
    
    def __str__(self):
        return f"{self.receipt_number} - {self.supplier.name} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if not self.receipt_number:
            from .services import PurchaseService
            self.receipt_number = PurchaseService.generate_receipt_number()
        super().save(*args, **kwargs)
    
    def calculate_totals(self):
        items = self.items.all()
        self.subtotal = sum(item.taxable_amount for item in items)
        self.tax_amount = sum(item.tax_amount for item in items)
        self.total_amount = self.subtotal + self.tax_amount
        self.save(update_fields=['subtotal', 'tax_amount', 'total_amount'])


class PurchaseReceiptItem(models.Model):
    """Line items for purchase receipts."""
    receipt = models.ForeignKey(
        PurchaseReceipt,
        on_delete=models.CASCADE,
        related_name='items'
    )
    purchase_order_item = models.ForeignKey(
        PurchaseOrderItem,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='receipt_items'
    )
    item_type = models.CharField(max_length=20, choices=[
        ('RAW_MATERIAL', 'Raw Material'),
        ('PACKAGING_MATERIAL', 'Packaging Material'),
    ])
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_price = models.DecimalField(max_digits=12, decimal_places=4)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    
    # Calculated
    discount_amount = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    taxable_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Batch tracking
    batch = models.ForeignKey(
        'inventory.Batch',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='receipt_items'
    )
    
    class Meta:
        db_table = 'purchases_purchase_receipt_item'
        verbose_name = 'Purchase Receipt Item'
        verbose_name_plural = 'Purchase Receipt Items'
        ordering = ['receipt', 'id']
    
    def __str__(self):
        item = self.raw_material or self.packaging_material
        return f"{self.receipt.receipt_number} - {item} x {self.quantity}"

    def save(self, *args, **kwargs):
        qty = self.quantity or Decimal('0')
        price = self.unit_price or Decimal('0')
        disc_pct = self.discount_percent or Decimal('0')
        gst = self.gst_rate or Decimal('0')
        if not self.line_total or self.line_total == Decimal('0'):
            self.discount_amount = (qty * price * disc_pct) / 100
            self.taxable_amount = (qty * price) - self.discount_amount
            self.tax_amount = (self.taxable_amount * gst) / 100
            self.line_total = self.taxable_amount + self.tax_amount
        super().save(*args, **kwargs)
        if self.receipt_id:
            self.receipt.calculate_totals()