# Sales app models
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.masters.models import Customer, ProductVariant, PriceList
from apps.inventory.models import StockLocation


class SalesOrder(models.Model):
    """Sales orders from salesmen."""
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('SUBMITTED', 'Submitted'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('INVOICED', 'Invoiced'),
        ('PARTIALLY_DISPATCHED', 'Partially Dispatched'),
        ('DISPATCHED', 'Dispatched'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    order_number = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='sales_orders'
    )
    salesman = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='sales_orders',
        limit_choices_to={'role': 'SALESMAN'}
    )
    price_list = models.ForeignKey(
        PriceList,
        on_delete=models.PROTECT,
        related_name='sales_orders'
    )
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='DRAFT')
    order_date = models.DateField(default=timezone.now)
    required_date = models.DateField(null=True, blank=True)
    
    # Approval
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_sales_orders'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Financial
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sales_sales_order'
        verbose_name = 'Sales Order'
        verbose_name_plural = 'Sales Orders'
        ordering = ['-order_date', '-created_at']
        indexes = [
            models.Index(fields=['status', 'order_date']),
            models.Index(fields=['customer', 'order_date']),
            models.Index(fields=['salesman', 'order_date']),
        ]
    
    def __str__(self):
        return f"{self.order_number} - {self.customer.name} ({self.get_status_display()})"
    
    def calculate_totals(self):
        """Calculate order totals from items."""
        from django.db.models import Sum
        items = self.items.all()
        self.subtotal = sum(item.taxable_amount for item in items)
        # Tax will be calculated per item based on GST
        self.tax_amount = sum(item.tax_amount for item in items)
        self.total_amount = self.subtotal + self.tax_amount
        self.save(update_fields=['subtotal', 'tax_amount', 'total_amount'])


class SalesOrderItem(models.Model):
    """Line items for sales orders."""
    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name='sales_order_items'
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    
    class Meta:
        db_table = 'sales_sales_order_item'
        verbose_name = 'Sales Order Item'
        verbose_name_plural = 'Sales Order Items'
        ordering = ['order', 'id']
    
    def __str__(self):
        return f"{self.order.order_number} - {self.product_variant} x {self.quantity}"
    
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


class SalesApproval(models.Model):
    """Approval workflow for sales orders."""
    ACTION_CHOICES = [
        ('APPROVE', 'Approve'),
        ('REJECT', 'Reject'),
        ('MODIFY', 'Modify'),
    ]
    
    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='approvals'
    )
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    performed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='sales_approvals'
    )
    performed_at = models.DateTimeField(auto_now_add=True)
    comments = models.TextField(blank=True)
    previous_status = models.CharField(max_length=30, choices=SalesOrder.STATUS_CHOICES)
    new_status = models.CharField(max_length=30, choices=SalesOrder.STATUS_CHOICES)
    
    class Meta:
        db_table = 'sales_sales_approval'
        verbose_name = 'Sales Approval'
        verbose_name_plural = 'Sales Approvals'
        ordering = ['-performed_at']
    
    def __str__(self):
        return f"{self.order.order_number} - {self.get_action_display()} by {self.performed_by}"


class Invoice(models.Model):
    """GST invoices."""
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('POSTED', 'Posted'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    TYPE_CHOICES = [
        ('TAX_INVOICE', 'Tax Invoice'),
        ('BILL_OF_SUPPLY', 'Bill of Supply'),
        ('EXPORT_INVOICE', 'Export Invoice'),
    ]
    
    invoice_number = models.CharField(max_length=50, unique=True)
    invoice_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='TAX_INVOICE')
    financial_year = models.CharField(max_length=9)  # e.g., "2024-25"
    date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    
    # References
    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.PROTECT,
        related_name='invoices'
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='invoices'
    )
    
    # Seller details (from settings)
    seller_name = models.CharField(max_length=200)
    seller_address = models.TextField()
    seller_gstin = models.CharField(max_length=15)
    seller_state = models.CharField(max_length=100)
    
    # Buyer details
    buyer_name = models.CharField(max_length=200)
    buyer_address = models.TextField()
    buyer_gstin = models.CharField(max_length=15, blank=True)
    buyer_state = models.CharField(max_length=100)
    place_of_supply = models.CharField(max_length=100)
    
    # Financial
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    amount_in_words = models.TextField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='posted_invoices'
    )
    
    # Cancellation
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='cancelled_invoices'
    )
    cancellation_reason = models.TextField(blank=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sales_invoice'
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['invoice_number']),
            models.Index(fields=['date', 'status']),
            models.Index(fields=['customer', 'date']),
            models.Index(fields=['financial_year', 'status']),
        ]
    
    def __str__(self):
        return f"{self.invoice_number} - {self.customer.name} ({self.get_status_display()})"
    
    @property
    def is_intra_state(self):
        return self.buyer_state == self.seller_state
    
    def calculate_gst(self):
        """Calculate GST breakdown."""
        from apps.gst.services import GSTService
        return GSTService.calculate_invoice_gst(self)


class InvoiceItem(models.Model):
    """Line items for invoices."""
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items'
    )
    sales_order_item = models.ForeignKey(
        SalesOrderItem,
        on_delete=models.PROTECT,
        related_name='invoice_items'
    )
    product_variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name='invoice_items'
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    hsn_code = models.CharField(max_length=20)
    
    # Calculated fields
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    taxable_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    cgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    sgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    igst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    class Meta:
        db_table = 'sales_invoice_item'
        verbose_name = 'Invoice Item'
        verbose_name_plural = 'Invoice Items'
        ordering = ['invoice', 'id']
    
    def __str__(self):
        return f"{self.invoice.invoice_number} - {self.product_variant} x {self.quantity}"


class Dispatch(models.Model):
    """Dispatch/delivery records."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('DISPATCHED', 'Dispatched'),
        ('DELIVERED', 'Delivered'),
        ('RETURNED', 'Returned'),
    ]
    
    dispatch_number = models.CharField(max_length=50, unique=True)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='dispatches'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    dispatch_date = models.DateField(default=timezone.now)
    delivery_date = models.DateField(null=True, blank=True)
    
    # Transport
    transporter_name = models.CharField(max_length=200, blank=True)
    vehicle_number = models.CharField(max_length=20, blank=True)
    lr_number = models.CharField(max_length=50, blank=True)
    
    # Responsibility
    dispatched_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='dispatched_orders'
    )
    received_by = models.CharField(max_length=200, blank=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sales_dispatch'
        verbose_name = 'Dispatch'
        verbose_name_plural = 'Dispatches'
        ordering = ['-dispatch_date', '-created_at']
    
    def __str__(self):
        return f"{self.dispatch_number} - {self.invoice.invoice_number} ({self.get_status_display()})"


class DispatchItem(models.Model):
    """Items in a dispatch."""
    dispatch = models.ForeignKey(
        Dispatch,
        on_delete=models.CASCADE,
        related_name='items'
    )
    invoice_item = models.ForeignKey(
        InvoiceItem,
        on_delete=models.PROTECT,
        related_name='dispatch_items'
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'sales_dispatch_item'
        verbose_name = 'Dispatch Item'
        verbose_name_plural = 'Dispatch Items'
        ordering = ['dispatch', 'id']
    
    def __str__(self):
        return f"{self.dispatch.dispatch_number} - {self.invoice_item.product_variant} x {self.quantity}"


class SalesReturn(models.Model):
    """Sales returns."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('RECEIVED', 'Received'),
    ]
    
    return_number = models.CharField(max_length=50, unique=True)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='returns'
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='sales_returns'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    return_date = models.DateField(default=timezone.now)
    reason = models.TextField()
    
    # Financial
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Responsibility
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_returns'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_returns'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sales_sales_return'
        verbose_name = 'Sales Return'
        verbose_name_plural = 'Sales Returns'
        ordering = ['-return_date', '-created_at']
    
    def __str__(self):
        return f"{self.return_number} - {self.invoice.invoice_number}"


class SalesReturnItem(models.Model):
    """Items in a sales return."""
    return_order = models.ForeignKey(
        SalesReturn,
        on_delete=models.CASCADE,
        related_name='items'
    )
    invoice_item = models.ForeignKey(
        InvoiceItem,
        on_delete=models.PROTECT,
        related_name='return_items'
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'sales_sales_return_item'
        verbose_name = 'Sales Return Item'
        verbose_name_plural = 'Sales Return Items'
        ordering = ['return_order', 'id']