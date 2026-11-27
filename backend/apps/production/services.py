# Production app services
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.accounts.models import User
from apps.inventory.services import InventoryService
from apps.inventory.models import StockMovement, StockLocation
from .models import (
    BillOfMaterials, BOMItem, ProductionRun,
    ProductionMaterialIssue, ProductionOutput, ProductionWaste
)


class ProductionService:
    """Core production service for BOM calculations and production execution."""
    
    @staticmethod
    def generate_run_number() -> str:
        """Generate a unique production run number atomically."""
        from apps.core.sequences import DocumentSequence
        return DocumentSequence.next('PRN')
    
    @classmethod
    def calculate_bom_requirements(cls, bom: BillOfMaterials, production_quantity: Decimal) -> list:
        """
        Calculate material requirements for a production quantity based on BOM.
        Returns list of dicts with material details and required quantities.
        """
        scale_factor = production_quantity / bom.batch_size
        requirements = []
        
        for item in bom.items.all():
            required_qty = item.quantity * scale_factor
            
            if item.item_type == 'RAW_MATERIAL':
                requirements.append({
                    'item_type': 'RAW_MATERIAL',
                    'material': item.raw_material,
                    'bom_item': item,
                    'standard_quantity': required_qty,
                    'unit': item.unit,
                })
            else:
                requirements.append({
                    'item_type': 'PACKAGING_MATERIAL',
                    'material': item.packaging_material,
                    'bom_item': item,
                    'standard_quantity': required_qty,
                    'unit': item.unit,
                })
        
        return requirements
    
    @classmethod
    def check_material_availability(cls, requirements: list, location: StockLocation) -> dict:
        """Check if materials are available for production."""
        from apps.inventory.models import InventoryItem
        
        results = {
            'available': True,
            'items': [],
            'shortages': []
        }
        
        for req in requirements:
            if req['item_type'] == 'RAW_MATERIAL':
                item = InventoryItem.objects.filter(
                    item_type='RAW_MATERIAL',
                    raw_material=req['material'],
                    location=location
                ).first()
            else:
                item = InventoryItem.objects.filter(
                    item_type='PACKAGING_MATERIAL',
                    packaging_material=req['material'],
                    location=location
                ).first()
            
            available_qty = item.current_quantity if item else Decimal('0')
            required_qty = req['standard_quantity']
            shortage = required_qty - available_qty if available_qty < required_qty else Decimal('0')
            
            item_result = {
                'material': req['material'],
                'required': required_qty,
                'available': available_qty,
                'shortage': shortage,
                'unit': req['unit'].code,
            }
            results['items'].append(item_result)
            
            if shortage > 0:
                results['available'] = False
                results['shortages'].append(item_result)
        
        return results
    
    @classmethod
    @transaction.atomic
    def create_production_run(cls, product_variant, planned_quantity, planned_date, 
                              location, created_by, bom=None, supervisor=None) -> ProductionRun:
        """Create a new production run with BOM requirements."""
        if bom is None:
            bom = BillOfMaterials.get_active_bom(product_variant)
            if not bom:
                raise ValueError(f"No active BOM found for {product_variant}")
        
        run = ProductionRun.objects.create(
            run_number=cls.generate_run_number(),
            product_variant=product_variant,
            bom=bom,
            planned_quantity=planned_quantity,
            planned_date=planned_date,
            created_by=created_by,
            supervisor=supervisor,
            status='PLANNED'
        )
        
        # Create material issue records with standard quantities
        cls.create_material_issue_lines(run, created_by)
        
        return run

    @classmethod
    def create_material_issue_lines(cls, production_run: ProductionRun, created_by: User) -> list:
        """Create the planned BOM issue lines for an existing run."""
        requirements = cls.calculate_bom_requirements(production_run.bom, production_run.planned_quantity)
        issues = []
        for req in requirements:
            if req['item_type'] == 'RAW_MATERIAL':
                issue = ProductionMaterialIssue.objects.create(
                    production_run=production_run,
                    item_type='RAW_MATERIAL',
                    raw_material=req['material'],
                    bom_item=req['bom_item'],
                    standard_quantity=req['standard_quantity'],
                    actual_quantity=Decimal('0'),
                    unit=req['unit'],
                    unit_cost=req['material'].current_avg_cost,
                    issued_by=created_by,
                )
            else:
                issue = ProductionMaterialIssue.objects.create(
                    production_run=production_run,
                    item_type='PACKAGING_MATERIAL',
                    packaging_material=req['material'],
                    bom_item=req['bom_item'],
                    standard_quantity=req['standard_quantity'],
                    actual_quantity=Decimal('0'),
                    unit=req['unit'],
                    unit_cost=req['material'].current_avg_cost,
                    issued_by=created_by,
                )
            issues.append(issue)
        return issues
    
    @classmethod
    @transaction.atomic
    def issue_materials(cls, production_run: ProductionRun, issues: list, 
                        location: StockLocation, issued_by: User) -> list:
        """
        Issue materials for production run.
        issues: list of dicts with 'material_issue_id', 'actual_quantity', 'batch_id' (optional)
        """
        if production_run.status not in ['PLANNED', 'IN_PROGRESS']:
            raise ValueError("Cannot issue materials for this run status")
        
        created_movements = []
        
        for issue_data in issues:
            material_issue = ProductionMaterialIssue.objects.get(
                id=issue_data['material_issue_id'],
                production_run=production_run
            )
            
            if material_issue.actual_quantity and material_issue.actual_quantity > 0:
                raise ValueError(f"Materials for {material_issue} have already been issued.")

            actual_qty = issue_data['actual_quantity']
            if actual_qty <= 0:
                raise ValueError(f"Actual quantity must be positive for {material_issue}")
            
            # Update material issue
            material_issue.actual_quantity = actual_qty
            material_issue.issued_at = timezone.now()
            material_issue.issued_by = issued_by
            if 'batch_id' in issue_data:
                material_issue.batch_id = issue_data['batch_id']
            material_issue.save()
            
            # Create stock movement (negative for issue)
            movement = StockMovement.objects.create(
                movement_number=InventoryService.generate_movement_number('PRD-ISS'),
                date=timezone.now(),
                movement_type='PRODUCTION_ISSUE',
                source_document_type='PRODUCTION_RUN',
                source_document_id=production_run.id,
                source_document_ref=production_run.run_number,
                item_type=material_issue.item_type,
                raw_material=material_issue.raw_material,
                packaging_material=material_issue.packaging_material,
                quantity=-actual_qty,  # Negative for issue
                unit=material_issue.unit,
                unit_cost=material_issue.unit_cost,
                total_value=actual_qty * material_issue.unit_cost,
                batch=material_issue.batch,
                location=location,
                created_by=issued_by,
                remarks=f"Material issue for {production_run.run_number}"
            )
            
            InventoryService.post_movement(movement)
            created_movements.append(movement)
        
        # Update run status
        production_run.status = 'IN_PROGRESS'
        production_run.actual_start_date = timezone.now()
        production_run.save()
        
        return created_movements
    
    @classmethod
    @transaction.atomic
    def record_output(cls, production_run: ProductionRun, output_data: dict,
                      location: StockLocation, recorded_by: User) -> ProductionOutput:
        """Record production output and update inventory."""
        if production_run.status != 'IN_PROGRESS':
            raise ValueError("Can only record output for IN_PROGRESS runs")
        
        good_qty = output_data['good_quantity']
        damaged_qty = output_data.get('damaged_packaging_quantity', Decimal('0'))
        waste_qty = output_data.get('waste_quantity', Decimal('0'))
        cartons_used = output_data.get('cartons_used', 0)
        
        # Create output record
        output = ProductionOutput.objects.create(
            production_run=production_run,
            good_quantity=good_qty,
            damaged_packaging_quantity=damaged_qty,
            waste_quantity=waste_qty,
            cartons_used=cartons_used,
            recorded_by=recorded_by,
            notes=output_data.get('notes', '')
        )
        
        # Calculate variances
        expected = production_run.planned_quantity
        yield_variance = ((good_qty - expected) / expected) * 100 if expected > 0 else Decimal('0')
        
        from django.conf import settings
        tolerance = Decimal(str(getattr(settings, 'BOM_TOLERANCE_PERCENT', 3)))
        
        production_run.good_output_quantity = good_qty
        production_run.damaged_packaging_quantity = damaged_qty
        production_run.waste_quantity = waste_qty
        production_run.yield_variance_percent = yield_variance
        production_run.yield_variance_flagged = abs(yield_variance) > tolerance
        production_run.actual_end_date = timezone.now()
        production_run.status = 'COMPLETED'
        production_run.save()
        

        # Record damaged packaging as wastage if any
        if damaged_qty > 0:
            packaging_issues = production_run.material_issues.filter(item_type='PACKAGING_MATERIAL')
            for pkg_issue in packaging_issues:
                ProductionWaste.objects.create(
                    production_run=production_run,
                    waste_type='PACKAGING',
                    packaging_material=pkg_issue.packaging_material,
                    quantity=min(damaged_qty, pkg_issue.actual_quantity),
                    unit=pkg_issue.unit,
                    unit_cost=pkg_issue.unit_cost,
                    reason="Damaged packaging during production",
                    recorded_by=recorded_by
                )

        # Record process waste if any
        if waste_qty > 0:
            ProductionWaste.objects.create(
                production_run=production_run,
                waste_type='PROCESS',
                quantity=waste_qty,
                unit=production_run.product_variant.unit,
                unit_cost=Decimal('0'),
                reason="Process loss during production",
                recorded_by=recorded_by
            )

        # Cost the run before posting so the immutable ledger never needs to be
        # edited after the finished-goods movement is posted.
        total_cost = cls._compute_production_cost(production_run)
        cost_per_packet = total_cost / good_qty if good_qty > 0 else Decimal('0')
        production_run.total_production_cost = total_cost
        production_run.cost_per_packet = cost_per_packet
        production_run.save(update_fields=['total_production_cost', 'cost_per_packet'])

        fg_movement = StockMovement.objects.create(
            movement_number=InventoryService.generate_movement_number('PRD-OUT'),
            date=timezone.now(),
            movement_type='PRODUCTION_OUTPUT',
            source_document_type='PRODUCTION_RUN',
            source_document_id=production_run.id,
            source_document_ref=production_run.run_number,
            item_type='FINISHED_GOOD',
            product_variant=production_run.product_variant,
            quantity=good_qty,
            unit=production_run.product_variant.unit,
            unit_cost=cost_per_packet,
            total_value=good_qty * cost_per_packet,
            location=location,
            created_by=recorded_by,
            remarks=f"Production output for {production_run.run_number}"
        )

        InventoryService.post_movement(fg_movement)

        return output
    
    @classmethod
    @transaction.atomic
    def calculate_production_cost(cls, production_run: ProductionRun) -> dict:
        """Calculate production cost without mutating the posted ledger."""
        total_material_cost = sum(issue.total_cost for issue in production_run.material_issues.all())
        waste_cost = production_run.waste_records.aggregate(
            total=Sum('total_cost')
        )['total'] or Decimal('0')

        total_cost = cls._compute_production_cost(production_run)
        good_output = production_run.good_output_quantity
        cost_per_packet = total_cost / good_output if good_output > 0 else Decimal('0')

        production_run.total_production_cost = total_cost
        production_run.cost_per_packet = cost_per_packet
        production_run.save(update_fields=['total_production_cost', 'cost_per_packet'])

        return {
            'total_material_cost': total_material_cost,
            'labour_cost': production_run.labour_cost,
            'power_gas_cost': production_run.power_gas_cost,
            'other_overhead_cost': production_run.other_overhead_cost,
            'waste_cost': waste_cost,
            'total_production_cost': total_cost,
            'good_output': good_output,
            'cost_per_packet': cost_per_packet,
        }

    @classmethod
    def _compute_production_cost(cls, production_run: ProductionRun) -> Decimal:
        """Compute total run cost from issued material, overhead and waste."""
        total_material_cost = sum(issue.total_cost for issue in production_run.material_issues.all())
        waste_cost = production_run.waste_records.aggregate(
            total=Sum('total_cost')
        )['total'] or Decimal('0')
        return (
            total_material_cost
            + production_run.labour_cost
            + production_run.power_gas_cost
            + production_run.other_overhead_cost
            + waste_cost
        )

    @classmethod
    def get_production_variance_report(cls, production_run: ProductionRun) -> dict:
        """Get detailed variance report for a production run."""
        material_issues = production_run.material_issues.all()
        
        material_variances = []
        for issue in material_issues:
            material_variances.append({
                'material': issue.raw_material.name if issue.raw_material else issue.packaging_material.name,
                'item_type': issue.item_type,
                'standard_quantity': issue.standard_quantity,
                'actual_quantity': issue.actual_quantity,
                'variance_quantity': issue.actual_quantity - issue.standard_quantity,
                'variance_percent': issue.consumption_variance_percent,
                'flagged': issue.consumption_variance_flagged,
                'unit': issue.unit.code,
                'unit_cost': issue.unit_cost,
                'standard_cost': issue.standard_quantity * issue.unit_cost,
                'actual_cost': issue.total_cost,
            })
        
        yield_variance = {
            'expected_output': production_run.planned_quantity,
            'actual_good_output': production_run.good_output_quantity,
            'variance_quantity': production_run.good_output_quantity - production_run.planned_quantity,
            'variance_percent': production_run.yield_variance_percent,
            'flagged': production_run.yield_variance_flagged,
        }
        
        costing = cls.calculate_production_cost(production_run)
        
        return {
            'production_run': production_run.run_number,
            'product': str(production_run.product_variant),
            'planned_date': production_run.planned_date,
            'actual_start': production_run.actual_start_date,
            'actual_end': production_run.actual_end_date,
            'status': production_run.status,
            'material_variances': material_variances,
            'yield_variance': yield_variance,
            'costing': costing,
            'waste_records': [
                {
                    'type': w.get_waste_type_display(),
                    'material': w.raw_material.name if w.raw_material else 
                              w.packaging_material.name if w.packaging_material else
                              w.product_variant.name if w.product_variant else 'Process',
                    'quantity': w.quantity,
                    'unit': w.unit.code,
                    'cost': w.total_cost,
                    'reason': w.reason,
                }
                for w in production_run.waste_records.all()
            ],
        }