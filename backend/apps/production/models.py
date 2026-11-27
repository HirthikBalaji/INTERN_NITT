# Production app models
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.masters.models import ProductVariant, RawMaterial, PackagingMaterial, UnitOfMeasurement


class BillOfMaterials(models.Model):
    """Bill of Materials for finished products."""
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name='boms'
    )
    version = models.PositiveIntegerField(default=1)
    batch_size = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('1'),
        help_text="Expected output quantity per batch"
    )
    batch_unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='boms',
        limit_choices_to={'category': 'COUNT'}
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    yield_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('100'),
        help_text="Expected yield percentage"
    )
    tolerance_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('3'),
        help_text="Acceptable variance tolerance percentage"
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_boms'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_boms'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'production_bill_of_materials'
        unique_together = ['product_variant', 'version']
        verbose_name = 'Bill of Materials'
        verbose_name_plural = 'Bills of Materials'
        ordering = ['product_variant', '-version']
    
    def __str__(self):
        return f"BOM v{self.version} - {self.product_variant} (Batch: {self.batch_size} {self.batch_unit.code})"
    
    @classmethod
    def get_active_bom(cls, product_variant, date=None):
        """Get active BOM for a product variant on a given date."""
        if date is None:
            date = timezone.now().date()
        
        return cls.objects.filter(
            product_variant=product_variant,
            is_active=True,
            effective_from__lte=date,
        ).filter(
            models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
        ).order_by('-version').first()


class BOMItem(models.Model):
    """Individual items in a BOM."""
    ITEM_TYPE_CHOICES = [
        ('RAW_MATERIAL', 'Raw Material'),
        ('PACKAGING_MATERIAL', 'Packaging Material'),
    ]
    
    bom = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.CASCADE,
        related_name='items'
    )
    item_type = models.CharField(max_length=20, choices=ITEM_TYPE_CHOICES)
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bom_items'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bom_items'
    )
    quantity = models.DecimalField(
        max_digits=20,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='bom_items'
    )
    is_optional = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'production_bom_item'
        verbose_name = 'BOM Item'
        verbose_name_plural = 'BOM Items'
        ordering = ['bom', 'item_type', 'id']
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(item_type='RAW_MATERIAL', raw_material__isnull=False) |
                    models.Q(item_type='PACKAGING_MATERIAL', packaging_material__isnull=False)
                ),
                name='bom_item_type_reference_check'
            ),
        ]
    
    def __str__(self):
        item = self.raw_material or self.packaging_material
        return f"{self.bom} - {item} x {self.quantity} {self.unit.code}"
    
    def get_standard_consumption(self, production_quantity: Decimal) -> Decimal:
        """Calculate standard consumption for a given production quantity."""
        # Scale BOM quantity by production quantity / batch size
        scale_factor = production_quantity / self.bom.batch_size
        return self.quantity * scale_factor


class ProductionRun(models.Model):
    """Production run records."""
    STATUS_CHOICES = [
        ('PLANNED', 'Planned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    run_number = models.CharField(max_length=50, unique=True)
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name='production_runs'
    )
    bom = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.PROTECT,
        related_name='production_runs',
        help_text="BOM version used for this run"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLANNED')
    planned_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    planned_date = models.DateField()
    actual_start_date = models.DateTimeField(null=True, blank=True)
    actual_end_date = models.DateTimeField(null=True, blank=True)
    
    # Actual output
    good_output_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    damaged_packaging_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    waste_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Variance tracking
    yield_variance_percent = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0'))
    yield_variance_flagged = models.BooleanField(default=False)
    
    # Cost tracking
    labour_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    power_gas_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    other_overhead_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_production_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    # Responsibility
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_production_runs'
    )
    supervisor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='supervised_production_runs'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_production_runs'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'production_production_run'
        verbose_name = 'Production Run'
        verbose_name_plural = 'Production Runs'
        ordering = ['-planned_date', '-created_at']
        indexes = [
            models.Index(fields=['status', 'planned_date']),
            models.Index(fields=['product_variant', 'planned_date']),
        ]
    
    def __str__(self):
        return f"{self.run_number} - {self.product_variant} ({self.get_status_display()})"
    
    @property
    def expected_output(self):
        """Expected output based on BOM and planned quantity."""
        return self.planned_quantity
    
    @property
    def actual_total_output(self):
        """Total actual output (good + damaged + waste)."""
        return self.good_output_quantity + self.damaged_packaging_quantity + self.waste_quantity
    
    @property
    def yield_percent(self):
        """Actual yield percentage."""
        if self.expected_output > 0:
            return (self.good_output_quantity / self.expected_output) * 100
        return Decimal('0')


class ProductionMaterialIssue(models.Model):
    """Materials issued for a production run."""
    production_run = models.ForeignKey(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name='material_issues'
    )
    item_type = models.CharField(max_length=20, choices=BOMItem.ITEM_TYPE_CHOICES)
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='production_issues'
    )
    packaging_material = models.ForeignKey(
        PackagingMaterial,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='production_issues'
    )
    bom_item = models.ForeignKey(
        BOMItem,
        on_delete=models.PROTECT,
        related_name='production_issues'
    )
    standard_quantity = models.DecimalField(max_digits=20, decimal_places=4)
    actual_quantity = models.DecimalField(max_digits=20, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=4)
    total_cost = models.DecimalField(max_digits=20, decimal_places=4)
    consumption_variance_percent = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0'))
    consumption_variance_flagged = models.BooleanField(default=False)
    issued_at = models.DateTimeField(default=timezone.now)
    issued_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='issued_materials'
    )
    batch = models.ForeignKey(
        'inventory.Batch',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='production_issues'
    )
    
    class Meta:
        db_table = 'production_material_issue'
        verbose_name = 'Production Material Issue'
        verbose_name_plural = 'Production Material Issues'
        ordering = ['production_run', 'item_type', 'id']
    
    def __str__(self):
        item = self.raw_material or self.packaging_material
        return f"{self.production_run} - {item}: Std {self.standard_quantity}, Actual {self.actual_quantity}"
    
    def save(self, *args, **kwargs):
        # Calculate variance
        if self.standard_quantity > 0:
            self.consumption_variance_percent = (
                (self.actual_quantity - self.standard_quantity) / self.standard_quantity
            ) * 100
            from django.conf import settings
            tolerance = getattr(settings, 'BOM_TOLERANCE_PERCENT', 3)
            self.consumption_variance_flagged = abs(self.consumption_variance_percent) > tolerance
        
        # Calculate total cost
        self.total_cost = self.actual_quantity * self.unit_cost
        super().save(*args, **kwargs)


class ProductionOutput(models.Model):
    """Production output recording."""
    production_run = models.OneToOneField(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name='output_record'
    )
    good_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    damaged_packaging_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    waste_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cartons_used = models.PositiveIntegerField(default=0)
    recorded_at = models.DateTimeField(default=timezone.now)
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='recorded_outputs'
    )
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'production_output'
        verbose_name = 'Production Output'
        verbose_name_plural = 'Production Outputs'
    
    def __str__(self):
        return f"{self.production_run} - Good: {self.good_quantity}, Damaged: {self.damaged_packaging_quantity}, Waste: {self.waste_quantity}"


class ProductionWaste(models.Model):
    """Detailed waste recording for production runs."""
    WASTE_TYPE_CHOICES = [
        ('RAW_MATERIAL', 'Raw Material Waste'),
        ('PACKAGING', 'Packaging Waste'),
        ('FINISHED_GOOD', 'Finished Good Waste'),
        ('PROCESS', 'Process Loss'),
    ]
    
    production_run = models.ForeignKey(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name='waste_records'
    )
    waste_type = models.CharField(max_length=20, choices=WASTE_TYPE_CHOICES)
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
    quantity = models.DecimalField(max_digits=20, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasurement, on_delete=models.PROTECT)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=4)
    total_cost = models.DecimalField(max_digits=20, decimal_places=4)
    reason = models.TextField()
    recorded_at = models.DateTimeField(default=timezone.now)
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='recorded_waste'
    )
    
    class Meta:
        db_table = 'production_waste'
        verbose_name = 'Production Waste'
        verbose_name_plural = 'Production Waste Records'
        ordering = ['production_run', 'waste_type']
    
    def __str__(self):
        return f"{self.production_run} - {self.get_waste_type_display()}: {self.quantity} {self.unit.code}"
    
    def save(self, *args, **kwargs):
        self.total_cost = self.quantity * self.unit_cost
        super().save(*args, **kwargs)