# Costing app models
from django.db import models
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.production.models import ProductionRun
from apps.masters.models import RawMaterial, PackagingMaterial, ProductVariant


class ProductCosting(models.Model):
    """Product costing records."""
    product_variant = models.OneToOneField(
        ProductVariant,
        on_delete=models.CASCADE,
        related_name='costing'
    )
    # Material costs per unit (packet)
    raw_material_cost = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    packaging_cost = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    # Overhead costs per unit (packet)
    labour_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    power_gas_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    other_overhead_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    # Total cost per packet
    total_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    # Selling price and margin
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    gross_contribution = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    margin_percent = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0'))
    
    # Calculation metadata
    last_calculated_at = models.DateTimeField(null=True, blank=True)
    last_calculated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='calculated_costings'
    )
    calculation_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'costing_product_costing'
        verbose_name = 'Product Costing'
        verbose_name_plural = 'Product Costings'
    
    def __str__(self):
        return f"{self.product_variant} - Cost: {self.total_cost_per_packet}, Price: {self.selling_price}"
    
    def calculate_margin(self):
        if self.selling_price > 0:
            self.gross_contribution = self.selling_price - self.total_cost_per_packet
            self.margin_percent = (self.gross_contribution / self.selling_price) * 100
        else:
            self.gross_contribution = Decimal('0')
            self.margin_percent = Decimal('0')
        self.save(update_fields=['gross_contribution', 'margin_percent'])


class ProductionRunCosting(models.Model):
    """Detailed costing for a production run."""
    production_run = models.OneToOneField(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name='detailed_costing'
    )
    
    # Material costs
    raw_material_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    packaging_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_material_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Overhead costs
    labour_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    power_gas_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    other_overhead_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_overhead_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Waste cost
    waste_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Totals
    total_production_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    good_output = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    # Per-unit breakdown
    material_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    labour_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    power_gas_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    overhead_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    waste_cost_per_packet = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal('0'))
    
    calculated_at = models.DateTimeField(auto_now_add=True)
    calculated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='calculated_run_costings'
    )
    
    class Meta:
        db_table = 'costing_production_run_costing'
        verbose_name = 'Production Run Costing'
        verbose_name_plural = 'Production Run Costings'
    
    def __str__(self):
        return f"{self.production_run} - Cost/Packet: {self.cost_per_packet}"


class CostingMaterialDetail(models.Model):
    """Material cost breakdown for production run costing."""
    costing = models.ForeignKey(
        ProductionRunCosting,
        on_delete=models.CASCADE,
        related_name='material_details'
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
    quantity_consumed = models.DecimalField(max_digits=20, decimal_places=4)
    unit = models.ForeignKey(
        'masters.UnitOfMeasurement',
        on_delete=models.PROTECT
    )
    unit_cost = models.DecimalField(max_digits=20, decimal_places=4)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    standard_quantity = models.DecimalField(max_digits=20, decimal_places=4)
    variance_quantity = models.DecimalField(max_digits=20, decimal_places=4)
    variance_cost = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'costing_material_detail'
        verbose_name = 'Costing Material Detail'
        verbose_name_plural = 'Costing Material Details'
    
    def __str__(self):
        item = self.raw_material or self.packaging_material
        return f"{self.costing} - {item}: {self.total_cost}"