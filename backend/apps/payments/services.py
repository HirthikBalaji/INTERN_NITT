# Payments app services
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import User
from apps.sales.models import Invoice

from .models import Payment, PaymentAllocation, CustomerReceivable, Expense, CostAllocation


class PaymentService:
    """Core payment service for payment processing and allocation."""
    
    @staticmethod
    def generate_payment_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('PMT')
    
    @classmethod
    @transaction.atomic
    def create_payment(cls, customer, amount, payment_date, payment_mode,
                       reference_number='', notes='', received_by=None) -> Payment:
        """Create a new payment."""
        payment = Payment.objects.create(
            payment_number=cls.generate_payment_number(),
            customer=customer,
            status='PENDING',
            payment_date=payment_date,
            payment_mode=payment_mode,
            reference_number=reference_number,
            amount=amount,
            unallocated_amount=amount,
            notes=notes,
            received_by=received_by,
        )
        return payment
    
    @classmethod
    @transaction.atomic
    def post_payment(cls, payment: Payment, posted_by: User) -> Payment:
        """Post a pending payment."""
        if payment.status != 'PENDING':
            raise ValueError("Only pending payments can be posted.")

        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if locked_payment.status != 'PENDING':
            raise ValueError("Only pending payments can be posted.")
        locked_payment.status = 'POSTED'
        locked_payment.posted_by = posted_by
        locked_payment.posted_at = timezone.now()
        locked_payment.save()
        
        # Create or update customer receivable
        receivable, _ = CustomerReceivable.objects.select_for_update().get_or_create(customer=locked_payment.customer)
        receivable.last_payment_date = locked_payment.payment_date
        receivable.refresh_balance()
        
        return locked_payment
    
    @classmethod
    @transaction.atomic
    def allocate_payment(cls, payment: Payment, allocations: list, allocated_by: User) -> list:
        """
        Allocate payment to invoices.
        allocations: list of dicts with 'invoice_id', 'amount'
        """
        if payment.status != 'POSTED':
            raise ValueError("Only posted payments can be allocated.")

        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if locked_payment.status != 'POSTED':
            raise ValueError("Only posted payments can be allocated.")
        if locked_payment.unallocated_amount <= Decimal('0.01'):
            raise ValueError("No unallocated amount available.")

        total_allocation = sum(a['amount'] for a in allocations)
        if total_allocation > locked_payment.unallocated_amount + Decimal('0.01'):
            raise ValueError(f"Allocation exceeds unallocated amount. Available: {locked_payment.unallocated_amount}")
        
        created_allocations = []
        
        for alloc_data in allocations:
            invoice_id = alloc_data['invoice_id']
            amount = alloc_data['amount']
            
            try:
                invoice = Invoice.objects.select_for_update().get(id=invoice_id, customer=payment.customer)
            except Invoice.DoesNotExist:
                raise ValueError(f"Invoice {invoice_id} not found for this customer.")
            
            if invoice.status != 'POSTED':
                raise ValueError(f"Invoice {invoice.invoice_number} is not posted.")
            
            # Check invoice outstanding
            allocated = invoice.payment_allocations.aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            outstanding = invoice.total_amount - allocated
            
            if amount > outstanding + Decimal('0.01'):
                raise ValueError(f"Allocation exceeds invoice outstanding. Outstanding: {outstanding}")
            
            allocation = PaymentAllocation.objects.create(
                payment=locked_payment,
                invoice=invoice,
                amount=amount,
                allocated_by=allocated_by,
            )
            created_allocations.append(allocation)
        
        # Update payment unallocated amount
        locked_payment.unallocated_amount -= total_allocation
        locked_payment.save(update_fields=['unallocated_amount'])
        
        # Update customer receivable
        receivable, _ = CustomerReceivable.objects.select_for_update().get_or_create(customer=locked_payment.customer)
        receivable.refresh_balance()
        
        return created_allocations
    
    @classmethod
    @transaction.atomic
    def auto_allocate_payment(cls, payment: Payment, allocated_by: User) -> list:
        """Automatically allocate payment to oldest invoices first (FIFO)."""
        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if locked_payment.status != 'POSTED':
            raise ValueError("Only posted payments can be allocated.")
        remaining = locked_payment.unallocated_amount

        # Get unpaid invoices ordered by due date
        invoices = Invoice.objects.filter(
            customer=payment.customer,
            status='POSTED'
        ).prefetch_related('payment_allocations').order_by('due_date', 'date')
        
        allocations = []
        
        for invoice in invoices:
            if remaining <= Decimal('0.01'):
                break
            
            allocated = invoice.payment_allocations.aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            outstanding = invoice.total_amount - allocated
            
            if outstanding > Decimal('0.01'):
                alloc_amount = min(remaining, outstanding)
                allocations.append({
                    'invoice_id': invoice.id,
                    'amount': alloc_amount,
                })
                remaining -= alloc_amount
        
        if not allocations:
            return []
        
        return cls.allocate_payment(locked_payment, allocations, allocated_by)
    
    @classmethod
    @transaction.atomic
    def cancel_payment(cls, payment: Payment, cancelled_by: User, reason: str) -> Payment:
        """Cancel a posted payment and reverse allocations."""
        if payment.status != 'POSTED':
            raise ValueError("Only posted payments can be cancelled.")

        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if locked_payment.status != 'POSTED':
            raise ValueError("Only posted payments can be cancelled.")
        # Reverse all allocations
        for allocation in locked_payment.allocations.all():
            allocation.delete()

        locked_payment.status = 'CANCELLED'
        locked_payment.cancelled_at = timezone.now()
        locked_payment.cancelled_by = cancelled_by
        locked_payment.cancellation_reason = reason
        locked_payment.unallocated_amount = locked_payment.amount
        locked_payment.save()
        
        # Update customer receivable
        receivable, _ = CustomerReceivable.objects.select_for_update().get_or_create(customer=locked_payment.customer)
        receivable.refresh_balance()
        
        return locked_payment
    
    @classmethod
    def get_customer_outstanding(cls, customer) -> dict:
        """Get customer outstanding with ageing."""
        receivable, _ = CustomerReceivable.objects.get_or_create(customer=customer)
        ageing = receivable.calculate_ageing()
        return ageing


class ExpenseService:
    """Expense and cost allocation service."""
    
    @staticmethod
    def generate_expense_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('EXP')
    
    @classmethod
    @transaction.atomic
    def create_expense(cls, category, date, amount, description,
                       vendor_name='', vendor_gstin='', reference_number='',
                       gst_amount=Decimal('0'), production_run=None,
                       recorded_by=None) -> Expense:
        """Create a new expense."""
        expense = Expense.objects.create(
            expense_number=cls.generate_expense_number(),
            category=category,
            date=date,
            amount=amount,
            gst_amount=gst_amount,
            description=description,
            vendor_name=vendor_name,
            vendor_gstin=vendor_gstin,
            reference_number=reference_number,
            production_run=production_run,
            recorded_by=recorded_by,
        )
        return expense
    
    @classmethod
    @transaction.atomic
    def allocate_cost(cls, production_run_id, expense, amount, allocated_by: User) -> CostAllocation:
        """Allocate expense cost to a production run."""
        from apps.production.models import ProductionRun

        try:
            production_run = ProductionRun.objects.get(pk=production_run_id)
        except (ProductionRun.DoesNotExist, ValueError, TypeError):
            raise ValueError('Production run not found.')

        if amount <= 0:
            raise ValueError('Allocation amount must be positive.')

        already_allocated = CostAllocation.objects.filter(
            production_run=production_run,
            expense=expense,
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        if already_allocated + amount > expense.amount:
            raise ValueError('Allocation exceeds the expense amount.')

        allocation = CostAllocation.objects.create(
            production_run=production_run,
            expense=expense,
            amount=amount,
            allocated_by=allocated_by,
        )
        return allocation