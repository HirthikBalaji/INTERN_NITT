# Payments app models
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.accounts.models import User
from apps.masters.models import Customer
from apps.sales.models import Invoice


class Payment(models.Model):
    """Customer payments."""
    PAYMENT_MODE_CHOICES = [
        ('CASH', 'Cash'),
        ('CHEQUE', 'Cheque'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('OTHER', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('POSTED', 'Posted'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    payment_number = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='payments'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    payment_date = models.DateField(default=timezone.now)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODE_CHOICES)
    reference_number = models.CharField(max_length=100, blank=True)
    
    # Financial
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    unallocated_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    
    # Metadata
    notes = models.TextField(blank=True)
    received_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='received_payments'
    )
    posted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='posted_payments'
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='cancelled_payments'
    )
    cancellation_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments_payment'
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        ordering = ['-payment_date', '-created_at']
    
    def __str__(self):
        return f"{self.payment_number} - {self.customer.name} - {self.amount}"
    
    @property
    def is_fully_allocated(self):
        return self.unallocated_amount <= Decimal('0.01')


class PaymentAllocation(models.Model):
    """Payment allocation to invoices."""
    payment = models.ForeignKey(
        Payment,
        on_delete=models.CASCADE,
        related_name='allocations'
    )
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='payment_allocations'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    allocated_at = models.DateTimeField(auto_now_add=True)
    allocated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='allocated_payments'
    )
    
    class Meta:
        db_table = 'payments_payment_allocation'
        verbose_name = 'Payment Allocation'
        verbose_name_plural = 'Payment Allocations'
        ordering = ['payment', 'allocated_at']
    
    def __str__(self):
        return f"{self.payment.payment_number} -> {self.invoice.invoice_number} ({self.amount})"


class CustomerReceivable(models.Model):
    """Customer outstanding balances."""
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name='receivable'
    )
    total_outstanding = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    last_invoice_date = models.DateField(null=True, blank=True)
    last_payment_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments_customer_receivable'
        verbose_name = 'Customer Receivable'
        verbose_name_plural = 'Customer Receivables'
    
    def __str__(self):
        return f"{self.customer.name} - Outstanding: {self.total_outstanding}"
    
    def calculate_ageing(self) -> dict:
        """Calculate receivable ageing buckets."""
        from apps.sales.models import Invoice
        from django.db.models import Sum
        
        today = timezone.now().date()
        
        # Get all posted invoices with outstanding
        invoices = Invoice.objects.filter(
            customer=self.customer,
            status='POSTED'
        ).prefetch_related('payment_allocations')
        
        buckets = {
            '0_30': Decimal('0'),
            '31_60': Decimal('0'),
            '61_90': Decimal('0'),
            '90_plus': Decimal('0'),
        }
        
        total_outstanding = Decimal('0')
        
        for invoice in invoices:
            allocated = invoice.payment_allocations.aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            
            outstanding = invoice.total_amount - allocated
            
            if outstanding > Decimal('0.01'):
                days_overdue = (today - invoice.due_date).days
                
                if days_overdue <= 30:
                    buckets['0_30'] += outstanding
                elif days_overdue <= 60:
                    buckets['31_60'] += outstanding
                elif days_overdue <= 90:
                    buckets['61_90'] += outstanding
                else:
                    buckets['90_plus'] += outstanding
                
                total_outstanding += outstanding
        
        return {
            'buckets': buckets,
            'total': total_outstanding,
        }
    
    def refresh_balance(self):
        """Refresh the total outstanding balance."""
        ageing = self.calculate_ageing()
        self.total_outstanding = ageing['total']
        self.save(update_fields=['total_outstanding', 'updated_at'])


class Expense(models.Model):
    """Business expenses."""
    CATEGORY_CHOICES = [
        ('LABOUR', 'Labour'),
        ('POWER_GAS', 'Power/Gas'),
        ('RENT', 'Rent'),
        ('TRANSPORT', 'Transport'),
        ('MAINTENANCE', 'Maintenance'),
        ('OFFICE', 'Office Expenses'),
        ('MARKETING', 'Marketing'),
        ('OTHER', 'Other'),
    ]
    
    expense_number = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    date = models.DateField(default=timezone.now)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    description = models.TextField()
    vendor_name = models.CharField(max_length=200, blank=True)
    vendor_gstin = models.CharField(max_length=15, blank=True)
    reference_number = models.CharField(max_length=100, blank=True)
    
    # Allocation
    production_run = models.ForeignKey(
        'production.ProductionRun',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='expenses'
    )
    
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='recorded_expenses'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments_expense'
        verbose_name = 'Expense'
        verbose_name_plural = 'Expenses'
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.expense_number} - {self.get_category_display()} - {self.amount}"


class CostAllocation(models.Model):
    """Cost allocation to production runs."""
    production_run = models.ForeignKey(
        'production.ProductionRun',
        on_delete=models.CASCADE,
        related_name='cost_allocations'
    )
    expense = models.ForeignKey(
        Expense,
        on_delete=models.PROTECT,
        related_name='cost_allocations'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    allocated_at = models.DateTimeField(auto_now_add=True)
    allocated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='allocated_costs'
    )
    
    class Meta:
        db_table = 'payments_cost_allocation'
        verbose_name = 'Cost Allocation'
        verbose_name_plural = 'Cost Allocations'
        ordering = ['production_run', 'allocated_at']