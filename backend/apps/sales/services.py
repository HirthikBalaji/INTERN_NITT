# Sales app services
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.accounts.models import User
from apps.inventory.services import InventoryService
from apps.inventory.models import StockMovement, StockLocation
from apps.gst.services import GSTService
from .models import (
    SalesOrder, SalesOrderItem, SalesApproval,
    Invoice, InvoiceItem, Dispatch, DispatchItem,
    SalesReturn, SalesReturnItem
)


class SalesService:
    """Core sales service for order processing, invoicing, and dispatch."""
    
    @staticmethod
    def generate_order_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('SO')

    @staticmethod
    def generate_invoice_number(financial_year: str) -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('INV', financial_year)
    @staticmethod
    def generate_dispatch_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('DSP')
    
    @staticmethod
    def generate_return_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('RET')

    @classmethod
    @transaction.atomic
    def create_sales_order(cls, customer, salesman, price_list, items, order_date=None, 
                           required_date=None, notes='') -> SalesOrder:
        """Create a new sales order with items."""
        if order_date is None:
            order_date = timezone.now().date()
        
        order = SalesOrder.objects.create(
            order_number=cls.generate_order_number(),
            customer=customer,
            salesman=salesman,
            price_list=price_list,
            status='DRAFT',
            order_date=order_date,
            required_date=required_date,
            notes=notes,
        )
        
        # Create items
        for item_data in items:
            product_variant = item_data['product_variant']
            quantity = item_data['quantity']
            
            # Get price from price list
            from apps.masters.models import ProductPrice
            price_obj = ProductPrice.objects.filter(
                price_list=price_list,
                product_variant=product_variant
            ).first()
            
            if not price_obj:
                raise ValueError(f"No price found for {product_variant} in price list {price_list}")
            
            unit_price = price_obj.price
            gst_rate = product_variant.product.gst_rate
            discount_percent = item_data.get('discount_percent', Decimal('0'))
            
            SalesOrderItem.objects.create(
                order=order,
                product_variant=product_variant,
                quantity=quantity,
                unit_price=unit_price,
                discount_percent=discount_percent,
                gst_rate=gst_rate,
            )
        
        order.calculate_totals()
        return order
    
    @classmethod
    @transaction.atomic
    def submit_order(cls, order: SalesOrder, salesman: User) -> SalesOrder:
        """Submit a draft order for approval."""
        if order.status != 'DRAFT':
            raise ValueError("Only draft orders can be submitted.")
        
        if order.salesman != salesman:
            raise ValueError("Salesman can only submit their own orders.")
        
        order.status = 'SUBMITTED'
        order.save()
        
        SalesApproval.objects.create(
            order=order,
            action='APPROVE',  # Request for approval
            performed_by=salesman,
            previous_status='DRAFT',
            new_status='SUBMITTED',
            comments='Order submitted for approval'
        )
        
        return order
    
    @classmethod
    @transaction.atomic
    def approve_order(cls, order: SalesOrder, admin: User, 
                      modified_items: list = None) -> SalesOrder:
        """Approve or reject a sales order."""
        if order.status != 'SUBMITTED':
            raise ValueError("Only submitted orders can be approved.")
        
        # Check stock availability
        if not cls._check_stock_availability(order):
            raise ValueError("Insufficient finished goods stock for this order.")
        
        order.status = 'APPROVED'
        order.approved_by = admin
        order.approved_at = timezone.now()
        order.save()
        
        SalesApproval.objects.create(
            order=order,
            action='APPROVE',
            performed_by=admin,
            previous_status='SUBMITTED',
            new_status='APPROVED',
            comments='Order approved'
        )
        
        return order
    
    @classmethod
    @transaction.atomic
    def reject_order(cls, order: SalesOrder, admin: User, reason: str) -> SalesOrder:
        """Reject a sales order."""
        if order.status != 'SUBMITTED':
            raise ValueError("Only submitted orders can be rejected.")
        
        order.status = 'REJECTED'
        order.rejection_reason = reason
        order.save()
        
        SalesApproval.objects.create(
            order=order,
            action='REJECT',
            performed_by=admin,
            previous_status='SUBMITTED',
            new_status='REJECTED',
            comments=reason
        )
        
        return order
    
    @classmethod
    def _check_stock_availability(cls, order: SalesOrder) -> bool:
        """Check if finished goods stock is available for the order."""
        from apps.inventory.models import InventoryItem
        
        location = StockLocation.objects.first()  # Default location
        if not location:
            return False
        
        for item in order.items.all():
            inv_item = InventoryItem.objects.filter(
                item_type='FINISHED_GOOD',
                product_variant=item.product_variant,
                location=location
            ).first()
            
            available = inv_item.current_quantity if inv_item else Decimal('0')
            if available < item.quantity:
                return False
        
        return True
    
    @classmethod
    @transaction.atomic
    def generate_invoice(cls, order: SalesOrder, admin: User) -> Invoice:
        """Generate GST invoice from approved sales order."""
        if order.status != 'APPROVED':
            raise ValueError("Only approved orders can be invoiced.")
        
        if order.invoices.exists():
            raise ValueError("Order already invoiced.")
        
        # Get financial year
        from datetime import date
        today = date.today()
        if today.month >= 4:  # April onwards
            fy = f"{today.year}-{str(today.year + 1)[-2:]}"
        else:
            fy = f"{today.year - 1}-{str(today.year)[-2:]}"
        
        # Calculate due date
        due_date = today + timezone.timedelta(days=order.customer.payment_terms_days)
        
        # Create invoice
        from django.conf import settings
        invoice = Invoice.objects.create(
            invoice_number=cls.generate_invoice_number(fy),
            financial_year=fy,
            date=today,
            due_date=due_date,
            sales_order=order,
            customer=order.customer,
            seller_name=getattr(settings, 'COMPANY_NAME', 'NIT Snacks Pvt Ltd'),
            seller_address=getattr(settings, 'COMPANY_ADDRESS', 'NIT Campus, Tiruchirappalli'),
            seller_gstin=getattr(settings, 'COMPANY_GSTIN', '33AAAAA0000A1Z5'),
            seller_state=getattr(settings, 'COMPANY_STATE', 'Tamil Nadu'),
            buyer_name=order.customer.name,
            buyer_address=order.customer.address,
            buyer_gstin=order.customer.gstin or '',
            buyer_state=order.customer.state,
            place_of_supply=order.customer.state,
            status='DRAFT',
        )
        
        # Create invoice items from order items
        for order_item in order.items.all():
            # Determine GST type
            is_intra = order.customer.state == invoice.seller_state
            
            if is_intra:
                cgst_rate = order_item.gst_rate / 2
                sgst_rate = order_item.gst_rate / 2
                igst_rate = Decimal('0')
            else:
                cgst_rate = Decimal('0')
                sgst_rate = Decimal('0')
                igst_rate = order_item.gst_rate
            
            discount_amount = (order_item.quantity * order_item.unit_price * order_item.discount_percent) / 100
            taxable_amount = (order_item.quantity * order_item.unit_price) - discount_amount
            
            cgst_amount = (taxable_amount * cgst_rate) / 100
            sgst_amount = (taxable_amount * sgst_rate) / 100
            igst_amount = (taxable_amount * igst_rate) / 100
            
            InvoiceItem.objects.create(
                invoice=invoice,
                sales_order_item=order_item,
                product_variant=order_item.product_variant,
                quantity=order_item.quantity,
                unit_price=order_item.unit_price,
                discount_percent=order_item.discount_percent,
                gst_rate=order_item.gst_rate,
                hsn_code=order_item.product_variant.product.hsn_code,
                discount_amount=discount_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                taxable_amount=taxable_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                cgst_rate=cgst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                sgst_rate=sgst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                igst_rate=igst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                cgst_amount=cgst_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                sgst_amount=sgst_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                igst_amount=igst_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                total_amount=(taxable_amount + cgst_amount + sgst_amount + igst_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            )
        
        # Calculate invoice totals
        cls._calculate_invoice_totals(invoice)
        
        # Update order status
        order.status = 'INVOICED'
        order.save()
        
        SalesApproval.objects.create(
            order=order,
            action='MODIFY',
            performed_by=admin,
            previous_status='APPROVED',
            new_status='INVOICED',
            comments=f'Invoice {invoice.invoice_number} generated'
        )
        
        return invoice
    
    @classmethod
    def _calculate_invoice_totals(cls, invoice: Invoice):
        """Calculate invoice totals from items."""
        items = invoice.items.all()
        
        invoice.subtotal = sum(item.taxable_amount for item in items)
        invoice.cgst_amount = sum(item.cgst_amount for item in items)
        invoice.sgst_amount = sum(item.sgst_amount for item in items)
        invoice.igst_amount = sum(item.igst_amount for item in items)
        invoice.total_tax = invoice.cgst_amount + invoice.sgst_amount + invoice.igst_amount
        invoice.total_amount = invoice.subtotal + invoice.total_tax
        
        # Amount in words (simplified)
        invoice.amount_in_words = cls._number_to_words(invoice.total_amount)
        
        invoice.save()
    
    @staticmethod
    def _number_to_words(amount: Decimal) -> str:
        """Convert amount to words (simplified for INR)."""
        # This is a simplified implementation
        return f"Rupees {amount:.2f} Only"
    
    @classmethod
    @transaction.atomic
    def post_invoice(cls, invoice: Invoice, admin: User) -> Invoice:
        """Post a draft invoice."""
        if invoice.status != 'DRAFT':
            raise ValueError("Only draft invoices can be posted.")
        
        invoice.status = 'POSTED'
        invoice.posted_at = timezone.now()
        invoice.posted_by = admin
        invoice.save()
        
        # Update customer receivable
        from apps.payments.models import CustomerReceivable
        receivable, _ = CustomerReceivable.objects.get_or_create(customer=invoice.customer)
        receivable.refresh_balance()
        
        return invoice
    
    @classmethod
    @transaction.atomic
    def create_dispatch(cls, invoice: Invoice, items: list, location: StockLocation,
                        dispatched_by: User, transporter_name='', vehicle_number='',
                        lr_number='', notes='') -> Dispatch:
        """Create dispatch and reduce finished goods inventory."""
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        if invoice.status != 'POSTED':
            raise ValueError("Only posted invoices can be dispatched.")
        
        dispatch = Dispatch.objects.create(
            dispatch_number=cls.generate_dispatch_number(),
            invoice=invoice,
            status='DISPATCHED',
            dispatch_date=timezone.now().date(),
            transporter_name=transporter_name,
            vehicle_number=vehicle_number,
            lr_number=lr_number,
            dispatched_by=dispatched_by,
            notes=notes,
        )
        
        # Create dispatch items and stock movements
        for item_data in items:
            invoice_item = item_data.get('invoice_item')
            if not isinstance(invoice_item, InvoiceItem):
                invoice_item = InvoiceItem.objects.select_for_update().get(
                    id=invoice_item, invoice=invoice
                )
            quantity = item_data['quantity']
            if invoice_item.invoice_id != invoice.id:
                raise ValueError("Dispatch item does not belong to the selected invoice.")

            already_dispatched = DispatchItem.objects.filter(
                invoice_item=invoice_item,
                dispatch__status__in=['PENDING', 'DISPATCHED', 'DELIVERED'],
            ).aggregate(total=Sum('quantity'))['total'] or Decimal('0')
            remaining = invoice_item.quantity - already_dispatched
            if quantity > remaining:
                raise ValueError(
                    f"Dispatch quantity exceeds remaining dispatchable quantity for "
                    f"{invoice_item.product_variant}. Remaining: {remaining}"
                )
            
            DispatchItem.objects.create(
                dispatch=dispatch,
                invoice_item=invoice_item,
                quantity=quantity,
            )
            
            # Create stock movement (negative for dispatch)
            movement = StockMovement.objects.create(
                movement_number=InventoryService.generate_movement_number('DSP'),
                date=timezone.now(),
                movement_type='SALES_DISPATCH',
                source_document_type='DISPATCH',
                source_document_id=dispatch.id,
                source_document_ref=dispatch.dispatch_number,
                item_type='FINISHED_GOOD',
                product_variant=invoice_item.product_variant,
                quantity=-quantity,
                unit=invoice_item.product_variant.unit,
                unit_cost=invoice_item.product_variant.current_avg_cost if hasattr(invoice_item.product_variant, 'current_avg_cost') else Decimal('0'),
                total_value=Decimal('0'),  # Will be set by inventory service
                location=location,
                created_by=dispatched_by,
                remarks=f"Dispatch {dispatch.dispatch_number} for invoice {invoice.invoice_number}"
            )
            
            InventoryService.post_movement(movement)
        
        # Derive order status from actual dispatched quantities, not invoice totals.
        dispatched_by_item = {
            row['invoice_item_id']: row['total']
            for row in DispatchItem.objects.filter(
                dispatch__invoice=invoice,
                dispatch__status__in=['PENDING', 'DISPATCHED', 'DELIVERED'],
            ).values('invoice_item_id').annotate(total=Sum('quantity'))
        }
        fully_dispatched = True
        any_dispatched = False
        for invoice_item in invoice.items.all():
            dispatched = dispatched_by_item.get(invoice_item.id, Decimal('0'))
            if dispatched > 0:
                any_dispatched = True
            if dispatched < invoice_item.quantity:
                fully_dispatched = False

        if fully_dispatched:
            invoice.sales_order.status = 'DISPATCHED'
        elif any_dispatched:
            invoice.sales_order.status = 'PARTIALLY_DISPATCHED'
        invoice.sales_order.save(update_fields=['status'])
        
        return dispatch
    
    @classmethod
    @transaction.atomic
    def process_sales_return(cls, invoice: Invoice, customer, items: list,
                             reason: str, created_by: User, location: StockLocation) -> SalesReturn:
        """Process a sales return and increase finished goods inventory."""
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        if invoice.status != 'POSTED':
            raise ValueError("Only posted invoices can be returned.")
        return_order = SalesReturn.objects.create(
            return_number=SalesService.generate_return_number(),
            invoice=invoice,
            customer=customer,
            status='PENDING',
            return_date=timezone.now().date(),
            reason=reason,
            created_by=created_by,
        )
        
        total_amount = Decimal('0')
        
        for item_data in items:
            invoice_item = item_data.get('invoice_item')
            if not isinstance(invoice_item, InvoiceItem):
                invoice_item = InvoiceItem.objects.select_for_update().get(
                    id=invoice_item, invoice=invoice
                )
            quantity = item_data['quantity']
            if invoice_item.invoice_id != invoice.id:
                raise ValueError("Return item does not belong to the selected invoice.")

            already_returned = SalesReturnItem.objects.filter(
                invoice_item=invoice_item,
                return_order__status__in=['PENDING', 'APPROVED', 'RECEIVED'],
            ).aggregate(total=Sum('quantity'))['total'] or Decimal('0')
            remaining = invoice_item.quantity - already_returned
            if quantity > remaining:
                raise ValueError(
                    f"Return quantity exceeds remaining returnable quantity for "
                    f"{invoice_item.product_variant}. Remaining: {remaining}"
                )
            
            line_total = (invoice_item.taxable_amount / invoice_item.quantity) * quantity if invoice_item.quantity > 0 else Decimal('0')
            line_total += (invoice_item.cgst_amount / invoice_item.quantity) * quantity if invoice_item.quantity > 0 else Decimal('0')
            line_total += (invoice_item.sgst_amount / invoice_item.quantity) * quantity if invoice_item.quantity > 0 else Decimal('0')
            line_total += (invoice_item.igst_amount / invoice_item.quantity) * quantity if invoice_item.quantity > 0 else Decimal('0')
            
            SalesReturnItem.objects.create(
                return_order=return_order,
                invoice_item=invoice_item,
                quantity=quantity,
                unit_price=invoice_item.unit_price,
                gst_rate=invoice_item.gst_rate,
                line_total=line_total,
            )
            
            total_amount += line_total
            
            # Create stock movement (positive for return)
            movement = StockMovement.objects.create(
                movement_number=InventoryService.generate_movement_number('RET'),
                date=timezone.now(),
                movement_type='SALES_RETURN',
                source_document_type='SALES_RETURN',
                source_document_id=return_order.id,
                source_document_ref=return_order.return_number,
                item_type='FINISHED_GOOD',
                product_variant=invoice_item.product_variant,
                quantity=quantity,
                unit=invoice_item.product_variant.unit,
                unit_cost=Decimal('0'),
                total_value=Decimal('0'),
                location=location,
                created_by=created_by,
                remarks=f"Sales return {return_order.return_number} for invoice {invoice.invoice_number}"
            )
            
            InventoryService.post_movement(movement)
        
        return_order.total_amount = total_amount
        return_order.save()
        
        return return_order