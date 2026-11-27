# Inventory app services - Core inventory engine
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, F
from django.utils import timezone
from apps.accounts.models import User
from apps.masters.models import UnitOfMeasurement
from .models import (
    InventoryItem, StockMovement, Batch, StockLocation,
    StockAdjustment, StockAdjustmentLine
)


class InventoryService:
    """Core inventory service for stock movements and balance management."""
    
    @staticmethod
    def generate_movement_number(prefix: str = 'STK') -> str:
        """Generate a unique movement number without a read-then-write race."""
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next(prefix)
    
    @staticmethod
    def convert_quantity(quantity: Decimal, from_unit: UnitOfMeasurement, to_unit: UnitOfMeasurement) -> Decimal:
        """Convert quantity between units using base unit conversion."""
        if from_unit == to_unit:
            return quantity
        
        # Convert to base unit first
        if from_unit.base_unit:
            base_qty = from_unit.to_base(quantity)
        else:
            base_qty = quantity
        
        # Convert from base unit to target unit
        if to_unit.base_unit:
            return to_unit.from_base(base_qty)
        else:
            return base_qty
    
    @classmethod
    def get_or_create_inventory_item(cls, item_type: str, location: StockLocation, **refs) -> InventoryItem:
        """Get or create the unique inventory balance for the given references."""
        filters = {'item_type': item_type, 'location': location}
        filters.update(refs)
        item, created = InventoryItem.objects.get_or_create(
            **filters,
            defaults={'current_quantity': Decimal('0'), 'current_value': Decimal('0'), 'avg_cost': Decimal('0')},
        )
        return item
    
    @classmethod
    @transaction.atomic
    def post_movement(cls, movement: StockMovement) -> StockMovement:
        """
        Post a stock movement and update inventory balances.
        This is the core atomic operation for inventory changes.
        """
        if movement.is_posted:
            raise ValueError("Movement already posted")
        
        # Validate movement
        cls._validate_movement(movement)
        
        # Lock the balance row before calculating and applying the movement.
        item = cls._get_inventory_item_for_movement(movement)
        item = InventoryItem.objects.select_for_update().get(pk=item.pk)
        
        # Check for negative stock (if not allowed)
        from django.conf import settings
        if not getattr(settings, 'ALLOW_NEGATIVE_STOCK', False) and movement.is_issue:
            if item.current_quantity + movement.quantity < 0:
                raise ValueError(
                    f"Insufficient stock for {item}. "
                    f"Available: {item.current_quantity}, Requested: {abs(movement.quantity)}"
                )
        
        # Calculate new weighted average cost for receipts
        if movement.is_receipt and movement.unit_cost > 0:
            cls._update_weighted_average_cost(item, movement)
        elif movement.is_issue:
            # For issues, use current avg cost if not specified
            if movement.unit_cost == 0:
                movement.unit_cost = item.avg_cost
                movement.total_value = abs(movement.quantity) * movement.unit_cost
        
        # Update inventory item
        item.current_quantity += movement.quantity
        item.current_value = item.current_quantity * item.avg_cost
        item.last_movement_date = movement.date
        item.save()
        
        # Mark movement as posted
        movement.is_posted = True
        movement.posted_at = timezone.now()
        movement.save()
        
        return movement
    
    @classmethod
    def _validate_movement(cls, movement: StockMovement):
        """Validate movement before posting."""
        if movement.quantity == 0:
            raise ValueError("Movement quantity cannot be zero")

        receipt_types = {
            'PURCHASE_RECEIPT', 'PRODUCTION_OUTPUT', 'SALES_RETURN',
            'POSITIVE_ADJUSTMENT', 'STOCK_TRANSFER_IN',
        }
        issue_types = {
            'PRODUCTION_ISSUE', 'SALES_DISPATCH', 'NEGATIVE_ADJUSTMENT',
            'STOCK_TRANSFER_OUT', 'WASTAGE', 'PRODUCTION_DAMAGED_PACKAGING',
        }
        if movement.movement_type in receipt_types and movement.quantity <= 0:
            raise ValueError(f"{movement.get_movement_type_display()} must have a positive quantity")
        if movement.movement_type in issue_types and movement.quantity >= 0:
            raise ValueError(f"{movement.get_movement_type_display()} must have a negative quantity")
        
        if not movement.unit:
            raise ValueError("Unit is required")
        
        if not movement.location:
            raise ValueError("Location is required")
        
        # Validate item reference matches movement type
        if movement.item_type == 'RAW_MATERIAL' and not movement.raw_material:
            raise ValueError("Raw material required for RAW_MATERIAL movement")
        elif movement.item_type == 'PACKAGING_MATERIAL' and not movement.packaging_material:
            raise ValueError("Packaging material required for PACKAGING_MATERIAL movement")
        elif movement.item_type in ['FINISHED_GOOD', 'WIP'] and not movement.product_variant:
            raise ValueError("Product variant required for FINISHED_GOOD/WIP movement")
    
    @classmethod
    def _get_inventory_item_for_movement(cls, movement: StockMovement) -> InventoryItem:
        """Get inventory item for movement, creating if necessary."""
        refs = {}
        if movement.item_type == 'RAW_MATERIAL':
            refs['raw_material'] = movement.raw_material
        elif movement.item_type == 'PACKAGING_MATERIAL':
            refs['packaging_material'] = movement.packaging_material
        else:
            refs['product_variant'] = movement.product_variant
        
        if movement.batch:
            refs['batch'] = movement.batch
        
        return cls.get_or_create_inventory_item(
            movement.item_type,
            movement.location,
            **refs
        )
    
    @classmethod
    def _update_weighted_average_cost(cls, item: InventoryItem, movement: StockMovement):
        """Update weighted average cost for receipt movements."""
        if item.current_quantity <= 0:
            # No existing stock, just use new cost
            item.avg_cost = movement.unit_cost
        else:
            # Weighted average: (existing_qty * existing_avg + new_qty * new_cost) / (existing_qty + new_qty)
            total_qty = item.current_quantity + movement.quantity
            if total_qty > 0:
                item.avg_cost = (
                    (item.current_quantity * item.avg_cost) +
                    (movement.quantity * movement.unit_cost)
                ) / total_qty
        
        item.current_value = item.current_quantity * item.avg_cost
    
    @classmethod
    @transaction.atomic
    def reverse_movement(cls, original_movement: StockMovement, user: User, reason: str) -> StockMovement:
        """Create and post a reversal movement for an existing posted movement."""
        if not original_movement.is_posted:
            raise ValueError("Can only reverse posted movements")
        
        # Create reversal movement
        reversal = StockMovement.objects.create(
            movement_number=cls.generate_movement_number('REV'),
            date=timezone.now(),
            movement_type=cls._get_reversal_type(original_movement.movement_type),
            source_document_type='MANUAL',
            source_document_id=original_movement.id,
            source_document_ref=f"Reversal of {original_movement.movement_number}: {reason}",
            item_type=original_movement.item_type,
            raw_material=original_movement.raw_material,
            packaging_material=original_movement.packaging_material,
            product_variant=original_movement.product_variant,
            quantity=-original_movement.quantity,  # Opposite quantity
            unit=original_movement.unit,
            unit_cost=original_movement.unit_cost,
            total_value=original_movement.total_value,
            batch=original_movement.batch,
            location=original_movement.location,
            to_location=original_movement.to_location,
            created_by=user,
            remarks=f"Reversal of {original_movement.movement_number}: {reason}"
        )
        
        cls.post_movement(reversal)
        return reversal
    
    @staticmethod
    def _get_reversal_type(original_type: str) -> str:
        """Map movement type to its reversal type."""
        reversal_map = {
            'PURCHASE_RECEIPT': 'NEGATIVE_ADJUSTMENT',
            'PRODUCTION_OUTPUT': 'WASTAGE',
            'SALES_RETURN': 'SALES_DISPATCH',
            'POSITIVE_ADJUSTMENT': 'NEGATIVE_ADJUSTMENT',
            'STOCK_TRANSFER_IN': 'STOCK_TRANSFER_OUT',
            'PRODUCTION_ISSUE': 'POSITIVE_ADJUSTMENT',
            'SALES_DISPATCH': 'SALES_RETURN',
            'NEGATIVE_ADJUSTMENT': 'POSITIVE_ADJUSTMENT',
            'STOCK_TRANSFER_OUT': 'STOCK_TRANSFER_IN',
            'WASTAGE': 'POSITIVE_ADJUSTMENT',
            'PRODUCTION_DAMAGED_PACKAGING': 'POSITIVE_ADJUSTMENT',
        }
        return reversal_map.get(original_type, 'NEGATIVE_ADJUSTMENT')
    
    @classmethod
    def get_stock_balance(cls, item_type: str, location: StockLocation, **refs) -> dict:
        """Get current stock balance for an item."""
        item = cls.get_or_create_inventory_item(item_type, location, **refs)
        return {
            'quantity': item.current_quantity,
            'value': item.current_value,
            'avg_cost': item.avg_cost,
            'unit': item.raw_material.unit if item.item_type == 'RAW_MATERIAL'
                    else item.packaging_material.unit if item.item_type == 'PACKAGING_MATERIAL'
                    else item.product_variant.unit,
        }
    
    @classmethod
    def get_stock_ledger(cls, item_type: str, location: StockLocation, **refs) -> list:
        """Get chronological stock ledger for an item."""
        filters = {'item_type': item_type, 'location': location, 'is_posted': True}
        filters.update(refs)
        
        movements = StockMovement.objects.filter(**filters).order_by('date', 'created_at')
        
        ledger = []
        running_balance = Decimal('0')
        
        for movement in movements:
            running_balance += movement.quantity
            ledger.append({
                'date': movement.date,
                'movement_number': movement.movement_number,
                'movement_type': movement.get_movement_type_display(),
                'source_document': movement.source_document_ref,
                'quantity': movement.quantity,
                'unit': movement.unit.code,
                'unit_cost': movement.unit_cost,
                'total_value': movement.total_value,
                'running_balance': running_balance,
                'created_by': movement.created_by.get_full_name() or movement.created_by.username,
            })
        
        return ledger
    
    @classmethod
    @transaction.atomic
    def post_adjustment(cls, adjustment: StockAdjustment, user: User) -> StockAdjustment:
        """Post a stock adjustment and create corresponding movements."""
        if adjustment.is_posted:
            raise ValueError("Adjustment already posted")
        
        for line in adjustment.lines.all():
            movement = StockMovement.objects.create(
                movement_number=cls.generate_movement_number('ADJ'),
                date=adjustment.date,
                movement_type='POSITIVE_ADJUSTMENT' if line.quantity > 0 else 'NEGATIVE_ADJUSTMENT',
                source_document_type='STOCK_ADJUSTMENT',
                source_document_id=adjustment.id,
                source_document_ref=adjustment.adjustment_number,
                item_type=line.item_type,
                raw_material=line.raw_material,
                packaging_material=line.packaging_material,
                product_variant=line.product_variant,
                quantity=line.quantity,
                unit=line.unit,
                unit_cost=line.unit_cost,
                total_value=abs(line.quantity) * line.unit_cost,
                batch=line.batch,
                location=line.location,
                created_by=user,
                approved_by=adjustment.approved_by,
                approved_at=adjustment.approved_at,
                remarks=line.remarks or adjustment.reason_description
            )
            cls.post_movement(movement)
        
        adjustment.is_posted = True
        adjustment.posted_at = timezone.now()
        adjustment.save()
        
        return adjustment