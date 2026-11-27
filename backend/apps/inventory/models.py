# Inventory app models - Ledger-based inventory architecture
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.masters.models import RawMaterial, PackagingMaterial, ProductVariant, UnitOfMeasurement


class StockLocation(models.Model):
    """Stock locations (warehouse, production floor, etc.)"""
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'inventory_stock_location'
        verbose_name = 'Stock Location'
        verbose_name_plural = 'Stock Locations'
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class InventoryItem(models.Model):
    """Abstract base for all inventory items."""
    ITEM_TYPE_CHOICES = [
        ('RAW_MATERIAL', 'Raw Material'),
        ('PACKAGING_MATERIAL', 'Packaging Material'),
        ('FINISHED_GOOD', 'Finished Good'),
        ('WIP', 'Work in Progress'),
    ]
    
    item_type = models.CharField(max_length=20, choices=ITEM_TYPE_CHOICES)
    # References - only one will be set based on item_type
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='inventory_items'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='inventory_items'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='inventory_items'
    )
    location = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        related_name='inventory_items'
    )
    batch = models.ForeignKey(
        'Batch',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='inventory_items'
    )
    
    # Current balance (materialized for performance, but source of truth is StockMovement)
    current_quantity = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        default=Decimal('0')
    )
    current_value = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        default=Decimal('0')
    )
    avg_cost = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        default=Decimal('0')
    )
    
    last_movement_date = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'inventory_inventory_item'
        verbose_name = 'Inventory Item'
        verbose_name_plural = 'Inventory Items'
        indexes = [
            models.Index(fields=['item_type', 'location']),
            models.Index(fields=['raw_material', 'location']),
            models.Index(fields=['packaging_material', 'location']),
            models.Index(fields=['product_variant', 'location']),
            models.Index(fields=['batch', 'location']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(item_type='RAW_MATERIAL', raw_material__isnull=False, packaging_material__isnull=True, product_variant__isnull=True) |
                    models.Q(item_type='PACKAGING_MATERIAL', packaging_material__isnull=False, raw_material__isnull=True, product_variant__isnull=True) |
                    models.Q(item_type__in=['FINISHED_GOOD', 'WIP'], product_variant__isnull=False, raw_material__isnull=True, packaging_material__isnull=True)
                ),
                name='inventory_item_type_reference_check'
            ),
            models.UniqueConstraint(
                models.F('item_type'),
                models.F('location'),
                models.functions.Coalesce('raw_material_id', models.Value(0)),
                models.functions.Coalesce('packaging_material_id', models.Value(0)),
                models.functions.Coalesce('product_variant_id', models.Value(0)),
                models.functions.Coalesce('batch_id', models.Value(0)),
                name='inventory_item_unique_balance',
            ),
        ]
    
    def __str__(self):
        if self.item_type == 'RAW_MATERIAL':
            ref = self.raw_material
        elif self.item_type == 'PACKAGING_MATERIAL':
            ref = self.packaging_material
        else:
            ref = self.product_variant
        return f"{self.item_type} - {ref} @ {self.location} ({self.current_quantity})"
    
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.item_type == 'RAW_MATERIAL' and not self.raw_material:
            raise ValidationError('Raw material is required for RAW_MATERIAL type.')
        elif self.item_type == 'PACKAGING_MATERIAL' and not self.packaging_material:
            raise ValidationError('Packaging material is required for PACKAGING_MATERIAL type.')
        elif self.item_type in ['FINISHED_GOOD', 'WIP'] and not self.product_variant:
            raise ValidationError('Product variant is required for FINISHED_GOOD/WIP type.')


class StockMovement(models.Model):
    """Immutable stock movement ledger - source of truth for inventory."""
    MOVEMENT_TYPE_CHOICES = [
        # Receipts (positive)
        ('PURCHASE_RECEIPT', 'Purchase Receipt'),
        ('PRODUCTION_OUTPUT', 'Production Output'),
        ('SALES_RETURN', 'Sales Return'),
        ('POSITIVE_ADJUSTMENT', 'Positive Adjustment'),
        ('STOCK_TRANSFER_IN', 'Stock Transfer In'),
        
        # Issues (negative)
        ('PRODUCTION_ISSUE', 'Production Material Issue'),
        ('SALES_DISPATCH', 'Sales Dispatch'),
        ('NEGATIVE_ADJUSTMENT', 'Negative Adjustment'),
        ('STOCK_TRANSFER_OUT', 'Stock Transfer Out'),
        ('WASTAGE', 'Wastage/Damage'),
        ('PRODUCTION_DAMAGED_PACKAGING', 'Damaged Packaging'),
    ]
    
    SOURCE_DOCUMENT_CHOICES = [
        ('PURCHASE_RECEIPT', 'Purchase Receipt'),
        ('PURCHASE_ORDER', 'Purchase Order'),
        ('PRODUCTION_RUN', 'Production Run'),
        ('SALES_ORDER', 'Sales Order'),
        ('INVOICE', 'Invoice'),
        ('DISPATCH', 'Dispatch'),
        ('SALES_RETURN', 'Sales Return'),
        ('STOCK_ADJUSTMENT', 'Stock Adjustment'),
        ('STOCK_TRANSFER', 'Stock Transfer'),
        ('MANUAL', 'Manual Entry'),
    ]
    
    # Core fields
    movement_number = models.CharField(max_length=50, unique=True)
    date = models.DateTimeField(default=timezone.now)
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_TYPE_CHOICES)
    source_document_type = models.CharField(max_length=30, choices=SOURCE_DOCUMENT_CHOICES)
    source_document_id = models.PositiveIntegerField()  # Generic FK to source document
    source_document_ref = models.CharField(max_length=100, blank=True)  # Human-readable ref
    
    # Item reference
    item_type = models.CharField(max_length=20, choices=InventoryItem.ITEM_TYPE_CHOICES)
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )
    
    # Quantity and valuation
    quantity = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        help_text="Positive for receipts, negative for issues"
    )
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )
    unit_cost = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        default=Decimal('0'),
        help_text="Cost per unit at time of movement"
    )
    total_value = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        default=Decimal('0'),
        help_text="quantity * unit_cost"
    )
    
    # Batch tracking
    batch = models.ForeignKey(
        'Batch',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )
    
    # Location
    location = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )
    to_location = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements_in'
    )
    
    # Responsibility
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_stock_movements'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_stock_movements'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    remarks = models.TextField(blank=True)
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'inventory_stock_movement'
        verbose_name = 'Stock Movement'
        verbose_name_plural = 'Stock Movements'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['movement_type', 'date']),
            models.Index(fields=['source_document_type', 'source_document_id']),
            models.Index(fields=['item_type', 'raw_material', 'date']),
            models.Index(fields=['item_type', 'packaging_material', 'date']),
            models.Index(fields=['item_type', 'product_variant', 'date']),
            models.Index(fields=['batch', 'date']),
            models.Index(fields=['location', 'date']),
            models.Index(fields=['is_posted', 'date']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(item_type='RAW_MATERIAL', raw_material__isnull=False, packaging_material__isnull=True, product_variant__isnull=True) |
                    models.Q(item_type='PACKAGING_MATERIAL', packaging_material__isnull=False, raw_material__isnull=True, product_variant__isnull=True) |
                    models.Q(item_type__in=['FINISHED_GOOD', 'WIP'], product_variant__isnull=False, raw_material__isnull=True, packaging_material__isnull=True)
                ),
                name='stock_movement_item_type_reference_check'
            ),
            models.CheckConstraint(check=models.Q(quantity__gt=0) | models.Q(quantity__lt=0), name='stock_movement_nonzero_quantity_check'),
            models.CheckConstraint(
                check=(
                    models.Q(movement_type__in=['PURCHASE_RECEIPT', 'PRODUCTION_OUTPUT', 'SALES_RETURN', 'POSITIVE_ADJUSTMENT', 'STOCK_TRANSFER_IN'], quantity__gt=0) |
                    models.Q(movement_type__in=['PRODUCTION_ISSUE', 'SALES_DISPATCH', 'NEGATIVE_ADJUSTMENT', 'STOCK_TRANSFER_OUT', 'WASTAGE', 'PRODUCTION_DAMAGED_PACKAGING'], quantity__lt=0)
                ),
                name='stock_movement_sign_type_check'
            ),
        ]
    
    def __str__(self):
        return f"{self.movement_number} - {self.get_movement_type_display()} - {self.quantity} {self.unit.code}"
    
    @property
    def is_receipt(self):
        return self.quantity > 0
    
    @property
    def is_issue(self):
        return self.quantity < 0
    
    @property
    def abs_quantity(self):
        return abs(self.quantity)


class Batch(models.Model):
    """Batch/lot tracking for materials and finished goods."""
    batch_number = models.CharField(max_length=50, unique=True)
    item_type = models.CharField(max_length=20, choices=InventoryItem.ITEM_TYPE_CHOICES)
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    manufacture_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    supplier = models.ForeignKey(
        'masters.Supplier',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    purchase_receipt = models.ForeignKey(
        'purchases.PurchaseReceipt',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    production_run = models.ForeignKey(
        'production.ProductionRun',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='batches'
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=4)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'inventory_batch'
        verbose_name = 'Batch'
        verbose_name_plural = 'Batches'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.batch_number} ({self.get_item_type_display()})"


class StockAdjustment(models.Model):
    """Authorized stock adjustments with reason."""
    ADJUSTMENT_REASON_CHOICES = [
        ('PHYSICAL_COUNT', 'Physical Count Variance'),
        ('DAMAGE', 'Damage/Loss'),
        ('THEFT', 'Theft'),
        ('EXPIRY', 'Expiry'),
        ('QUALITY_REJECTION', 'Quality Rejection'),
        ('RECLASSIFICATION', 'Reclassification'),
        ('OTHER', 'Other'),
    ]
    
    adjustment_number = models.CharField(max_length=50, unique=True)
    date = models.DateField()
    reason = models.CharField(max_length=30, choices=ADJUSTMENT_REASON_CHOICES)
    reason_description = models.TextField()
    
    # Lines
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_adjustments'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_adjustments'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'inventory_stock_adjustment'
        verbose_name = 'Stock Adjustment'
        verbose_name_plural = 'Stock Adjustments'
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.adjustment_number} - {self.get_reason_display()}"


class StockAdjustmentLine(models.Model):
    """Lines for stock adjustments."""
    adjustment = models.ForeignKey(
        StockAdjustment,
        on_delete=models.CASCADE,
        related_name='lines'
    )
    item_type = models.CharField(max_length=20, choices=InventoryItem.ITEM_TYPE_CHOICES)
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
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    location = models.ForeignKey(StockLocation, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=20, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=4)
    remarks = models.TextField(blank=True)
    
    class Meta:
        db_table = 'inventory_stock_adjustment_line'
        verbose_name = 'Stock Adjustment Line'
        verbose_name_plural = 'Stock Adjustment Lines'