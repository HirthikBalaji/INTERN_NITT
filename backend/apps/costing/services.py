# Costing app services
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.accounts.models import User
from apps.production.models import ProductionRun, ProductionMaterialIssue, ProductionWaste
from apps.inventory.models import InventoryItem
from .models import ProductCosting, ProductionRunCosting, CostingMaterialDetail


class CostingService:
    """Core costing service for product and production run costing."""
    
    @classmethod
    @transaction.atomic
    def calculate_production_run_costing(cls, production_run: ProductionRun, calculated_by: User) -> ProductionRunCosting:
        """Calculate detailed costing for a completed production run."""
        if production_run.status != 'COMPLETED':
            raise ValueError("Can only calculate costing for completed runs.")
        
        # Get material issues
        material_issues = production_run.material_issues.all()
        
        raw_material_cost = Decimal('0')
        packaging_cost = Decimal('0')
        
        # Delete existing material details
        ProductionRunCosting.objects.filter(production_run=production_run).delete()
        
        costing = ProductionRunCosting.objects.create(
            production_run=production_run,
            calculated_by=calculated_by,
        )
        
        # Process material issues
        for issue in material_issues:
            total_cost = issue.total_cost
            standard_cost = issue.standard_quantity * issue.unit_cost
            variance_cost = total_cost - standard_cost
            
            if issue.item_type == 'RAW_MATERIAL':
                raw_material_cost += total_cost
            else:
                packaging_cost += total_cost
            
            CostingMaterialDetail.objects.create(
                costing=costing,
                item_type=issue.item_type,
                raw_material=issue.raw_material,
                packaging_material=issue.packaging_material,
                quantity_consumed=issue.actual_quantity,
                unit=issue.unit,
                unit_cost=issue.unit_cost,
                total_cost=total_cost,
                standard_quantity=issue.standard_quantity,
                variance_quantity=issue.actual_quantity - issue.standard_quantity,
                variance_cost=variance_cost,
            )
        
        # Get overhead costs from run
        labour_cost = production_run.labour_cost
        power_gas_cost = production_run.power_gas_cost
        other_overhead_cost = production_run.other_overhead_cost
        
        # Get waste costs
        waste_cost = production_run.waste_records.aggregate(
            total=Sum('total_cost')
        )['total'] or Decimal('0')
        
        # Calculate totals
        total_material_cost = raw_material_cost + packaging_cost
        total_overhead_cost = labour_cost + power_gas_cost + other_overhead_cost
        total_production_cost = total_material_cost + total_overhead_cost + waste_cost
        
        good_output = production_run.good_output_quantity
        cost_per_packet = total_production_cost / good_output if good_output > 0 else Decimal('0')
        
        # Per-unit breakdown
        material_cost_per_packet = total_material_cost / good_output if good_output > 0 else Decimal('0')
        labour_cost_per_packet = labour_cost / good_output if good_output > 0 else Decimal('0')
        power_gas_cost_per_packet = power_gas_cost / good_output if good_output > 0 else Decimal('0')
        overhead_cost_per_packet = (power_gas_cost + other_overhead_cost) / good_output if good_output > 0 else Decimal('0')
        waste_cost_per_packet = waste_cost / good_output if good_output > 0 else Decimal('0')
        
        costing.raw_material_cost = raw_material_cost
        costing.packaging_cost = packaging_cost
        costing.total_material_cost = total_material_cost
        costing.labour_cost = labour_cost
        costing.power_gas_cost = power_gas_cost
        costing.other_overhead_cost = other_overhead_cost
        costing.total_overhead_cost = total_overhead_cost
        costing.waste_cost = waste_cost
        costing.total_production_cost = total_production_cost
        costing.good_output = good_output
        costing.cost_per_packet = cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.material_cost_per_packet = material_cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.labour_cost_per_packet = labour_cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.power_gas_cost_per_packet = power_gas_cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.overhead_cost_per_packet = overhead_cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.waste_cost_per_packet = waste_cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.save()
        
        # Update production run
        production_run.total_production_cost = total_production_cost
        production_run.cost_per_packet = cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        production_run.save(update_fields=['total_production_cost', 'cost_per_packet'])
        
        # Update product costing (simple moving average or latest)
        cls.update_product_costing(production_run, cost_per_packet)
        
        return costing
    
    @classmethod
    def update_product_costing(cls, production_run: ProductionRun, cost_per_packet: Decimal):
        """Update product costing with latest production run cost."""
        product_variant = production_run.product_variant
        costing, created = ProductCosting.objects.get_or_create(product_variant=product_variant)
        
        # Simple approach: use latest cost
        costing.raw_material_cost = cost_per_packet  # Will be split by material details
        costing.total_cost_per_packet = cost_per_packet.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        costing.last_calculated_at = timezone.now()
        costing.last_calculated_by = production_run.supervisor or production_run.created_by
        costing.calculation_notes = f"Updated from production run {production_run.run_number}"
        costing.save()
        
        # Calculate margin if selling price exists
        costing.calculate_margin()
    
    @classmethod
    def calculate_product_cost_from_bom(cls, product_variant, price_list=None) -> dict:
        """Calculate theoretical product cost from BOM."""
        from apps.production.models import BillOfMaterials
        
        bom = BillOfMaterials.get_active_bom(product_variant)
        if not bom:
            raise ValueError(f"No active BOM for {product_variant}")
        
        # Calculate material costs per batch
        raw_material_cost = Decimal('0')
        packaging_cost = Decimal('0')
        
        for item in bom.items.all():
            item_cost = item.quantity * (item.raw_material.current_avg_cost if item.item_type == 'RAW_MATERIAL' 
                                          else item.packaging_material.current_avg_cost)
            if item.item_type == 'RAW_MATERIAL':
                raw_material_cost += item_cost
            else:
                packaging_cost += item_cost
        
        # Per packet cost (batch size)
        batch_size = bom.batch_size
        raw_material_per_packet = raw_material_cost / batch_size if batch_size > 0 else Decimal('0')
        packaging_per_packet = packaging_cost / batch_size if batch_size > 0 else Decimal('0')
        
        return {
            'bom': bom,
            'batch_size': batch_size,
            'raw_material_cost_per_batch': raw_material_cost,
            'packaging_cost_per_batch': packaging_cost,
            'raw_material_per_packet': raw_material_per_packet,
            'packaging_per_packet': packaging_per_packet,
            'total_material_per_packet': raw_material_per_packet + packaging_per_packet,
        }
    
    @classmethod
    def get_cost_comparison_report(cls, product_variant) -> dict:
        """Compare theoretical BOM cost vs actual production cost."""
        bom_cost = cls.calculate_product_cost_from_bom(product_variant)
        
        # Get latest actual costing
        latest_run = product_variant.production_runs.filter(
            status='COMPLETED'
        ).order_by('-actual_end_date').first()
        
        actual_cost = None
        if latest_run and hasattr(latest_run, 'detailed_costing'):
            actual_cost = latest_run.detailed_costing
        
        return {
            'product_variant': product_variant,
            'bom_cost': bom_cost,
            'actual_cost': {
                'cost_per_packet': actual_cost.cost_per_packet if actual_cost else None,
                'material_per_packet': actual_cost.material_cost_per_packet if actual_cost else None,
                'labour_per_packet': actual_cost.labour_cost_per_packet if actual_cost else None,
                'power_gas_per_packet': actual_cost.power_gas_cost_per_packet if actual_cost else None,
                'waste_per_packet': actual_cost.waste_cost_per_packet if actual_cost else None,
                'production_run': latest_run.run_number if latest_run else None,
            },
            'variance': {
                'material': (actual_cost.material_cost_per_packet - bom_cost['total_material_per_packet']) 
                           if actual_cost else None,
                'total': (actual_cost.cost_per_packet - bom_cost['total_material_per_packet']) 
                        if actual_cost else None,
            }
        }
    
    @classmethod
    def get_all_product_costings(cls) -> list:
        """Get costing for all products."""
        costings = ProductCosting.objects.select_related(
            'product_variant', 'product_variant__product', 'product_variant__unit'
        ).all()
        
        results = []
        for costing in costings:
            results.append({
                'product_variant': costing.product_variant,
                'total_cost_per_packet': costing.total_cost_per_packet,
                'selling_price': costing.selling_price,
                'gross_contribution': costing.gross_contribution,
                'margin_percent': costing.margin_percent,
                'last_calculated': costing.last_calculated_at,
            })
        
        return results