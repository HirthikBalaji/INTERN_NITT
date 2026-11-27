# Purchases app services
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.accounts.models import User
from apps.inventory.services import InventoryService
from apps.inventory.models import StockMovement, StockLocation, Batch
from .models import (
    PurchaseOrder, PurchaseOrderItem,
    PurchaseReceipt, PurchaseReceiptItem
)
from apps.masters.models import RawMaterial, PackagingMaterial


class PurchaseService:
    """Core purchase service for order and receipt processing."""
    
    @staticmethod
    def generate_po_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('PO')

    @staticmethod
    def generate_receipt_number() -> str:
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('PR')
    
    @classmethod
    @transaction.atomic
    def create_purchase_order(cls, supplier, items, order_date=None, expected_date=None,
                              notes='', created_by=None) -> PurchaseOrder:
        """Create a new purchase order."""
        if order_date is None:
            order_date = timezone.now().date()
        
        order = PurchaseOrder.objects.create(
            order_number=cls.generate_po_number(),
            supplier=supplier,
            status='DRAFT',
            order_date=order_date,
            expected_date=expected_date,
            notes=notes,
            created_by=created_by,
        )
        
        for item_data in items:
            item_type = item_data['item_type']
            quantity = item_data['quantity']
            unit_price = item_data['unit_price']
            unit = item_data['unit']
            gst_rate = item_data.get('gst_rate', Decimal('5.00'))
            discount_percent = item_data.get('discount_percent', Decimal('0'))
            
            if item_type == 'RAW_MATERIAL':
                raw_material = item_data['raw_material']
                PurchaseOrderItem.objects.create(
                    order=order,
                    item_type='RAW_MATERIAL',
                    raw_material=raw_material,
                    quantity=quantity,
                    unit=unit,
                    unit_price=unit_price,
                    gst_rate=gst_rate,
                    discount_percent=discount_percent,
                )
            else:
                packaging_material = item_data['packaging_material']
                PurchaseOrderItem.objects.create(
                    order=order,
                    item_type='PACKAGING_MATERIAL',
                    packaging_material=packaging_material,
                    quantity=quantity,
                    unit=unit,
                    unit_price=unit_price,
                    gst_rate=gst_rate,
                    discount_percent=discount_percent,
                )
        
        order.calculate_totals()
        return order
    
    @classmethod
    @transaction.atomic
    def create_receipt(cls, purchase_order, receipt_date, supplier_invoice_number='',
                       supplier_invoice_date=None, items=None, received_by=None,
                       location=None, notes='') -> PurchaseReceipt:
        """Create a purchase receipt from a purchase order."""
        if items is None:
            items = []
        
        receipt = PurchaseReceipt.objects.create(
            receipt_number=cls.generate_receipt_number(),
            purchase_order=purchase_order,
            supplier=purchase_order.supplier,
            status='PENDING',
            receipt_date=receipt_date,
            supplier_invoice_number=supplier_invoice_number,
            supplier_invoice_date=supplier_invoice_date,
            received_by=received_by,
            notes=notes,
        )
        
        # If no items provided, create from all PO items
        if not items:
            for po_item in purchase_order.items.all():
                items.append({
                    'purchase_order_item': po_item.id,
                    'quantity': po_item.quantity,
                })
        
        for item_data in items:
            po_item = PurchaseOrderItem.objects.get(
                id=item_data['purchase_order_item'],
                order=purchase_order
            )
            
            quantity = item_data['quantity']
            if quantity <= 0:
                raise ValueError(f"Quantity must be positive for {po_item}")
            
            # Create or get batch
            batch = None
            if 'batch_id' in item_data:
                batch = Batch.objects.get(id=item_data['batch_id'])
            else:
                # Create new batch
                batch = Batch.objects.create(
                    batch_number=f"B-{timezone.now().strftime('%Y%m%d')}-{Batch.objects.count() + 1:04d}",
                    item_type=po_item.item_type,
                    raw_material=po_item.raw_material,
                    packaging_material=po_item.packaging_material,
                    manufacture_date=timezone.now().date(),
                    supplier=purchase_order.supplier,
                    purchase_receipt=receipt,
                    quantity=quantity,
                    unit=po_item.unit,
                    unit_cost=po_item.unit_price,
                )
            
            # Calculate amounts
            discount_amount = (quantity * po_item.unit_price * po_item.discount_percent) / 100
            taxable_amount = (quantity * po_item.unit_price) - discount_amount
            tax_amount = (taxable_amount * po_item.gst_rate) / 100
            line_total = taxable_amount + tax_amount
            
            PurchaseReceiptItem.objects.create(
                receipt=receipt,
                purchase_order_item=po_item,
                item_type=po_item.item_type,
                raw_material=po_item.raw_material,
                packaging_material=po_item.packaging_material,
                quantity=quantity,
                unit=po_item.unit,
                unit_price=po_item.unit_price,
                gst_rate=po_item.gst_rate,
                discount_percent=po_item.discount_percent,
                discount_amount=discount_amount.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
                taxable_amount=taxable_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                tax_amount=tax_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                line_total=line_total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                batch=batch,
            )
        
        receipt.calculate_totals()
        return receipt
    
    @classmethod
    @transaction.atomic
    def post_receipt(cls, receipt: PurchaseReceipt, location: StockLocation,
                     verified_by: User) -> PurchaseReceipt:
        """Post a purchase receipt and update inventory."""
        if receipt.status != 'PENDING':
            raise ValueError("Only pending receipts can be posted.")
        
        for item in receipt.items.all():
            # Create stock movement (positive for receipt)
            movement = StockMovement.objects.create(
                movement_number=InventoryService.generate_movement_number('PRCPT'),
                date=timezone.now(),
                movement_type='PURCHASE_RECEIPT',
                source_document_type='PURCHASE_RECEIPT',
                source_document_id=receipt.id,
                source_document_ref=receipt.receipt_number,
                item_type=item.item_type,
                raw_material=item.raw_material,
                packaging_material=item.packaging_material,
                quantity=item.quantity,
                unit=item.unit,
                unit_cost=item.unit_price,
                total_value=item.quantity * item.unit_price,
                batch=item.batch,
                location=location,
                created_by=receipt.received_by,
                approved_by=verified_by,
                approved_at=timezone.now(),
                remarks=f"Purchase receipt {receipt.receipt_number} from PO {receipt.purchase_order.order_number if receipt.purchase_order else 'DIRECT'}"
            )
            
            InventoryService.post_movement(movement)
            
            # Update weighted average cost on material master
            if item.item_type == 'RAW_MATERIAL' and item.raw_material:
                material = item.raw_material
                # Get current inventory item
                from apps.inventory.models import InventoryItem
                inv_item = InventoryItem.objects.filter(
                    item_type='RAW_MATERIAL',
                    raw_material=material,
                    location=location
                ).first()
                if inv_item and inv_item.current_quantity > 0:
                    material.current_avg_cost = inv_item.avg_cost
                    material.save(update_fields=['current_avg_cost'])
            
            elif item.item_type == 'PACKAGING_MATERIAL' and item.packaging_material:
                material = item.packaging_material
                from apps.inventory.models import InventoryItem
                inv_item = InventoryItem.objects.filter(
                    item_type='PACKAGING_MATERIAL',
                    packaging_material=material,
                    location=location
                ).first()
                if inv_item and inv_item.current_quantity > 0:
                    material.current_avg_cost = inv_item.avg_cost
                    material.save(update_fields=['current_avg_cost'])
        
        receipt.status = 'POSTED'
        receipt.verified_by = verified_by
        receipt.verified_at = timezone.now()
        receipt.save()
        
        # Update PO status
        if receipt.purchase_order:
            cls._update_po_status(receipt.purchase_order)
        
        return receipt
    
    @classmethod
    def _update_po_status(cls, po: PurchaseOrder):
        """Update purchase order status based on receipts."""
        from django.db.models import Sum
        received_qtys = {}
        
        for receipt in po.receipts.filter(status='POSTED'):
            for item in receipt.items.all():
                key = (item.item_type, item.raw_material_id, item.packaging_material_id)
                received_qtys[key] = received_qtys.get(key, Decimal('0')) + item.quantity
        
        all_received = True
        any_received = False
        
        for po_item in po.items.all():
            key = (po_item.item_type, po_item.raw_material_id, po_item.packaging_material_id)
            received = received_qtys.get(key, Decimal('0'))
            ordered = po_item.quantity
            
            if received >= ordered:
                continue
            elif received > 0:
                any_received = True
            all_received = False
        
        if all_received:
            po.status = 'RECEIVED'
        elif any_received:
            po.status = 'PARTIALLY_RECEIVED'
        else:
            po.status = 'CONFIRMED'  # or SENT
        
        po.save(update_fields=['status'])