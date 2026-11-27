# Masters app models
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from apps.accounts.models import User


class UnitOfMeasurement(models.Model):
    """Units of measurement with conversion support."""
    code = models.CharField(max_length=10, unique=True)  # kg, g, l, ml, pcs, pkt, ctn
    name = models.CharField(max_length=50)
    base_unit = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='derived_units'
    )
    conversion_factor = models.DecimalField(
        max_digits=20,
        decimal_places=10,
        default=Decimal('1'),
        help_text="Multiply by this factor to convert to base unit"
    )
    is_base = models.BooleanField(default=False)
    category = models.CharField(max_length=20, choices=[
        ('WEIGHT', 'Weight'),
        ('VOLUME', 'Volume'),
        ('COUNT', 'Count'),
        ('PACKAGING', 'Packaging'),
    ])
    description = models.TextField(blank=True)
    
    class Meta:
        db_table = 'masters_unit_of_measurement'
        verbose_name = 'Unit of Measurement'
        verbose_name_plural = 'Units of Measurement'
    
    def __str__(self):
        return f"{self.code} ({self.name})"
    
    def to_base(self, quantity: Decimal) -> Decimal:
        """Convert quantity to base unit."""
        return quantity * self.conversion_factor
    
    def from_base(self, quantity: Decimal) -> Decimal:
        """Convert quantity from base unit."""
        if self.conversion_factor == 0:
            return Decimal('0')
        return quantity / self.conversion_factor


class ProductCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'masters_product_category'
        verbose_name = 'Product Category'
        verbose_name_plural = 'Product Categories'
    
    def __str__(self):
        return self.name


class Product(models.Model):
    """Finished goods products."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name='products'
    )
    description = models.TextField(blank=True)
    hsn_code = models.CharField(max_length=20, blank=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='products',
        limit_choices_to={'category': 'COUNT'}
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'masters_product'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class ProductVariant(models.Model):
    """Product variants (e.g., Murukku 200g, Murukku 500g)."""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants'
    )
    code = models.CharField(max_length=50)
    name = models.CharField(max_length=200)
    weight = models.DecimalField(max_digits=10, decimal_places=3, help_text="Weight per unit in grams")
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='product_variants',
        limit_choices_to={'category': 'COUNT'}
    )
    packets_per_carton = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'masters_product_variant'
        unique_together = ['product', 'code']
        verbose_name = 'Product Variant'
        verbose_name_plural = 'Product Variants'
        ordering = ['product', 'code']
    
    def __str__(self):
        return f"{self.product.code} - {self.code} ({self.name})"


class Customer(models.Model):
    """Customers for sales."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    gstin = models.CharField(max_length=15, blank=True)
    pan = models.CharField(max_length=10, blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    payment_terms_days = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'masters_customer'
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    @property
    def is_interstate(self):
        from django.conf import settings
        return self.state != getattr(settings, 'COMPANY_STATE', 'Tamil Nadu')


class Supplier(models.Model):
    """Suppliers for purchases."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    gstin = models.CharField(max_length=15, blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    contact_person = models.CharField(max_length=100, blank=True)
    payment_terms_days = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'masters_supplier'
        verbose_name = 'Supplier'
        verbose_name_plural = 'Suppliers'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class RawMaterial(models.Model):
    """Raw materials for production."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='raw_materials',
        limit_choices_to={'category__in': ['WEIGHT', 'VOLUME']}
    )
    current_avg_cost = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0'),
        help_text="Weighted average cost per base unit"
    )
    reorder_level = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0')
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'masters_raw_material'
        verbose_name = 'Raw Material'
        verbose_name_plural = 'Raw Materials'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class PackagingMaterial(models.Model):
    """Packaging materials for production."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    unit = models.ForeignKey(
        UnitOfMeasurement,
        on_delete=models.PROTECT,
        related_name='packaging_materials',
        limit_choices_to={'category': 'PACKAGING'}
    )
    current_avg_cost = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0'),
        help_text="Weighted average cost per unit"
    )
    reorder_level = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0')
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'masters_packaging_material'
        verbose_name = 'Packaging Material'
        verbose_name_plural = 'Packaging Materials'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class PriceList(models.Model):
    """Price lists for different customer types."""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'masters_price_list'
        verbose_name = 'Price List'
        verbose_name_plural = 'Price Lists'
    
    def __str__(self):
        return self.name


class ProductPrice(models.Model):
    """Product prices in price lists."""
    price_list = models.ForeignKey(
        PriceList,
        on_delete=models.CASCADE,
        related_name='product_prices'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.CASCADE,
        related_name='prices'
    )
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    
    class Meta:
        db_table = 'masters_product_price'
        unique_together = ['price_list', 'product_variant']
        verbose_name = 'Product Price'
        verbose_name_plural = 'Product Prices'
    
    def __str__(self):
        return f"{self.price_list.name} - {self.product_variant} @ {self.price}"