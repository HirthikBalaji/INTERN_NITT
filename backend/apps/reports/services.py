# Reports app services
from decimal import Decimal
from django.db.models import Sum, Q, Count
from django.utils import timezone
from datetime import date, timedelta
from apps.sales.models import SalesOrder, Invoice, InvoiceItem, Dispatch, DispatchItem
from apps.purchases.models import PurchaseOrder, PurchaseReceipt, PurchaseReceiptItem
from apps.inventory.models import InventoryItem, StockMovement, StockLocation
from apps.production.models import ProductionRun, ProductionMaterialIssue, ProductionWaste
from apps.payments.models import Payment, PaymentAllocation, CustomerReceivable
from apps.costing.models import ProductCosting, ProductionRunCosting
from apps.masters.models import Customer, ProductVariant, RawMaterial, PackagingMaterial
from apps.gst.services import GSTService
import csv
import io
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side


class ReportService:
    """Core report generation service."""
    
    @staticmethod
    def get_date_range(from_date=None, to_date=None, period=None):
        """Get date range from parameters."""
        if from_date and to_date:
            return from_date, to_date
        elif period:
            # Parse period like "2024-01" or "2024-Q1"
            if '-' in period:
                year, month = period.split('-')
                from_date = date(int(year), int(month), 1)
                if int(month) == 12:
                    to_date = date(int(year) + 1, 1, 1) - timedelta(days=1)
                else:
                    to_date = date(int(year), int(month) + 1, 1) - timedelta(days=1)
            elif 'Q' in period:
                year, quarter = period.split('-Q')
                quarter = int(quarter)
                from_month = (quarter - 1) * 3 + 1
                to_month = quarter * 3
                from_date = date(int(year), from_month, 1)
                if to_month == 12:
                    to_date = date(int(year) + 1, 1, 1) - timedelta(days=1)
                else:
                    to_date = date(int(year), to_month + 1, 1) - timedelta(days=1)
            else:
                raise ValueError("Invalid period format")
        else:
            # Default to current month
            today = date.today()
            from_date = date(today.year, today.month, 1)
            if today.month == 12:
                to_date = date(today.year + 1, 1, 1) - timedelta(days=1)
            else:
                to_date = date(today.year, today.month + 1, 1) - timedelta(days=1)
        
        return from_date, to_date
    
    # ==================== SALES REPORTS ====================
    
    @classmethod
    def sales_register(cls, from_date, to_date, customer_id=None, product_id=None):
        """Sales register report."""
        invoices = Invoice.objects.filter(
            date__gte=from_date,
            date__lte=to_date,
            status='POSTED'
        ).select_related('customer', 'sales_order').prefetch_related('items__product_variant').order_by('date', 'invoice_number')
        
        if customer_id:
            invoices = invoices.filter(customer_id=customer_id)
        if product_id:
            invoices = invoices.filter(items__product_variant_id=product_id)
        
        data = []
        for inv in invoices:
            for item in inv.items.all():
                data.append({
                    'date': inv.date,
                    'invoice_number': inv.invoice_number,
                    'customer_code': inv.customer.code,
                    'customer_name': inv.customer.name,
                    'customer_state': inv.customer.state,
                    'product_code': item.product_variant.code,
                    'product_name': item.product_variant.name,
                    'quantity': item.quantity,
                    'unit_price': item.unit_price,
                    'discount_percent': item.discount_percent,
                    'taxable_amount': item.taxable_amount,
                    'gst_rate': item.gst_rate,
                    'cgst': item.cgst_amount,
                    'sgst': item.sgst_amount,
                    'igst': item.igst_amount,
                    'total_amount': item.total_amount,
                })
        
        return data
    
    @classmethod
    def customer_wise_sales(cls, from_date, to_date, customer_id=None):
        """Customer-wise sales summary."""
        invoices = Invoice.objects.filter(
            date__gte=from_date,
            date__lte=to_date,
            status='POSTED'
        ).select_related('customer')
        
        if customer_id:
            invoices = invoices.filter(customer_id=customer_id)
        
        summary = invoices.values('customer__code', 'customer__name', 'customer__state').annotate(
            invoice_count=Count('id'),
            total_taxable=Sum('subtotal'),
            total_cgst=Sum('cgst_amount'),
            total_sgst=Sum('sgst_amount'),
            total_igst=Sum('igst_amount'),
            total_amount=Sum('total_amount')
        ).order_by('-total_amount')
        
        return list(summary)
    
    @classmethod
    def product_wise_sales(cls, from_date, to_date, product_id=None):
        """Product-wise sales summary."""
        items = InvoiceItem.objects.filter(
            invoice__date__gte=from_date,
            invoice__date__lte=to_date,
            invoice__status='POSTED'
        ).select_related('product_variant', 'product_variant__product', 'product_variant__unit')
        
        if product_id:
            items = items.filter(product_variant_id=product_id)
        
        summary = items.values(
            'product_variant__code', 'product_variant__name', 
            'product_variant__product__code', 'product_variant__product__name',
            'product_variant__unit__code'
        ).annotate(
            total_quantity=Sum('quantity'),
            total_taxable=Sum('taxable_amount'),
            total_cgst=Sum('cgst_amount'),
            total_sgst=Sum('sgst_amount'),
            total_igst=Sum('igst_amount'),
            total_amount=Sum('total_amount')
        ).order_by('-total_quantity')
        
        return list(summary)
    
    @classmethod
    def gst_outward_summary(cls, from_date, to_date):
        """GST outward supplies summary."""
        invoices = Invoice.objects.filter(
            date__gte=from_date,
            date__lte=to_date,
            status='POSTED'
        )
        
        intra_state = invoices.filter(buyer_state__iexact='Tamil Nadu')
        inter_state = invoices.exclude(buyer_state__iexact='Tamil Nadu')
        
        intra = intra_state.aggregate(
            count=Count('id'),
            taxable=Sum('subtotal'),
            cgst=Sum('cgst_amount'),
            sgst=Sum('sgst_amount'),
        )
        
        inter = inter_state.aggregate(
            count=Count('id'),
            taxable=Sum('subtotal'),
            igst=Sum('igst_amount'),
        )
        
        return {
            'intra_state': {
                'invoice_count': intra['count'] or 0,
                'taxable_amount': float(intra['taxable'] or 0),
                'cgst': float(intra['cgst'] or 0),
                'sgst': float(intra['sgst'] or 0),
            },
            'inter_state': {
                'invoice_count': inter['count'] or 0,
                'taxable_amount': float(inter['taxable'] or 0),
                'igst': float(inter['igst'] or 0),
            },
            'total': {
                'invoice_count': (intra['count'] or 0) + (inter['count'] or 0),
                'taxable_amount': float((intra['taxable'] or 0) + (inter['taxable'] or 0)),
                'total_tax': float((intra['cgst'] or 0) + (intra['sgst'] or 0) + (inter['igst'] or 0)),
            }
        }
    
    # ==================== PURCHASE REPORTS ====================
    
    @classmethod
    def purchase_register(cls, from_date, to_date, supplier_id=None):
        """Purchase register report."""
        receipts = PurchaseReceipt.objects.filter(
            receipt_date__gte=from_date,
            receipt_date__lte=to_date,
            status='POSTED'
        ).select_related('supplier', 'purchase_order').prefetch_related('items__raw_material', 'items__packaging_material').order_by('receipt_date', 'receipt_number')
        
        if supplier_id:
            receipts = receipts.filter(supplier_id=supplier_id)
        
        data = []
        for receipt in receipts:
            for item in receipt.items.all():
                material = item.raw_material or item.packaging_material
                data.append({
                    'date': receipt.receipt_date,
                    'receipt_number': receipt.receipt_number,
                    'supplier_code': receipt.supplier.code,
                    'supplier_name': receipt.supplier.name,
                    'supplier_state': receipt.supplier.state,
                    'po_number': receipt.purchase_order.order_number,
                    'material_code': material.code if material else 'N/A',
                    'material_name': material.name if material else 'N/A',
                    'item_type': item.item_type,
                    'quantity': item.quantity,
                    'unit_price': item.unit_price,
                    'taxable_amount': item.taxable_amount,
                    'gst_rate': item.gst_rate,
                    'tax_amount': item.tax_amount,
                    'total_amount': item.line_total,
                })
        
        return data
    
    # ==================== INVENTORY REPORTS ====================
    
    @classmethod
    def raw_material_stock(cls, location_id=None):
        """Raw material stock summary."""
        items = InventoryItem.objects.filter(item_type='RAW_MATERIAL').select_related(
            'raw_material', 'raw_material__unit', 'location', 'batch'
        )
        
        if location_id:
            items = items.filter(location_id=location_id)
        
        data = []
        for item in items:
            data.append({
                'material_code': item.raw_material.code,
                'material_name': item.raw_material.name,
                'unit': item.raw_material.unit.code,
                'location': item.location.code,
                'batch': item.batch.batch_number if item.batch else 'N/A',
                'quantity': item.current_quantity,
                'avg_cost': item.avg_cost,
                'value': item.current_value,
                'reorder_level': item.raw_material.reorder_level,
            })
        
        return data
    
    @classmethod
    def packaging_stock(cls, location_id=None):
        """Packaging material stock summary."""
        items = InventoryItem.objects.filter(item_type='PACKAGING_MATERIAL').select_related(
            'packaging_material', 'packaging_material__unit', 'location', 'batch'
        )
        
        if location_id:
            items = items.filter(location_id=location_id)
        
        data = []
        for item in items:
            data.append({
                'material_code': item.packaging_material.code,
                'material_name': item.packaging_material.name,
                'unit': item.packaging_material.unit.code,
                'location': item.location.code,
                'batch': item.batch.batch_number if item.batch else 'N/A',
                'quantity': item.current_quantity,
                'avg_cost': item.avg_cost,
                'value': item.current_value,
                'reorder_level': item.packaging_material.reorder_level,
            })
        
        return data
    
    @classmethod
    def finished_goods_stock(cls, location_id=None):
        """Finished goods stock summary."""
        items = InventoryItem.objects.filter(item_type='FINISHED_GOOD').select_related(
            'product_variant', 'product_variant__product', 'product_variant__unit', 'location', 'batch'
        )
        
        if location_id:
            items = items.filter(location_id=location_id)
        
        data = []
        for item in items:
            data.append({
                'product_code': item.product_variant.code,
                'product_name': item.product_variant.name,
                'category': item.product_variant.product.category.name,
                'unit': item.product_variant.unit.code,
                'location': item.location.code,
                'batch': item.batch.batch_number if item.batch else 'N/A',
                'quantity': item.current_quantity,
                'avg_cost': item.avg_cost,
                'value': item.current_value,
            })
        
        return data
    
    @classmethod
    def stock_ledger(cls, from_date, to_date, item_type=None, material_id=None, location_id=None):
        """Detailed stock ledger."""
        movements = StockMovement.objects.filter(
            date__gte=from_date,
            date__lte=to_date,
            is_posted=True
        ).select_related(
            'raw_material', 'packaging_material', 'product_variant',
            'unit', 'location', 'to_location', 'batch', 'created_by'
        ).order_by('date', 'created_at')
        
        if item_type:
            movements = movements.filter(item_type=item_type)
        if material_id:
            if item_type == 'RAW_MATERIAL':
                movements = movements.filter(raw_material_id=material_id)
            elif item_type == 'PACKAGING_MATERIAL':
                movements = movements.filter(packaging_material_id=material_id)
            else:
                movements = movements.filter(product_variant_id=material_id)
        if location_id:
            movements = movements.filter(location_id=location_id)
        
        data = []
        for mov in movements:
            item_name = ''
            if mov.item_type == 'RAW_MATERIAL':
                item_name = mov.raw_material.name if mov.raw_material else 'N/A'
            elif mov.item_type == 'PACKAGING_MATERIAL':
                item_name = mov.packaging_material.name if mov.packaging_material else 'N/A'
            else:
                item_name = mov.product_variant.name if mov.product_variant else 'N/A'
            
            data.append({
                'date': mov.date,
                'movement_number': mov.movement_number,
                'movement_type': mov.get_movement_type_display(),
                'item_type': mov.get_item_type_display(),
                'item_name': item_name,
                'quantity': mov.quantity,
                'unit': mov.unit.code,
                'unit_cost': mov.unit_cost,
                'total_value': mov.total_value,
                'location': mov.location.code,
                'to_location': mov.to_location.code if mov.to_location else '',
                'batch': mov.batch.batch_number if mov.batch else '',
                'source_document': mov.source_document_ref,
                'created_by': mov.created_by.get_full_name() or mov.created_by.username,
            })
        
        return data
    
    # ==================== PRODUCTION REPORTS ====================
    
    @classmethod
    def production_register(cls, from_date, to_date, product_id=None):
        """Production register report."""
        runs = ProductionRun.objects.filter(
            planned_date__gte=from_date,
            planned_date__lte=to_date
        ).select_related('product_variant', 'bom', 'supervisor').prefetch_related(
            'material_issues', 'waste_records'
        ).order_by('planned_date', 'run_number')
        
        if product_id:
            runs = runs.filter(product_variant_id=product_id)
        
        data = []
        for run in runs:
            data.append({
                'run_number': run.run_number,
                'date': run.planned_date,
                'product_code': run.product_variant.code,
                'product_name': run.product_variant.name,
                'bom_version': run.bom.version,
                'planned_qty': run.planned_quantity,
                'good_output': run.good_output_quantity,
                'damaged_packaging': run.damaged_packaging_quantity,
                'waste': run.waste_quantity,
                'yield_percent': run.yield_percent,
                'yield_variance': run.yield_variance_percent,
                'yield_flagged': run.yield_variance_flagged,
                'status': run.get_status_display(),
                'supervisor': run.supervisor.get_full_name() if run.supervisor else '',
                'total_cost': run.total_production_cost,
                'cost_per_packet': run.cost_per_packet,
            })
        
        return data
    
    @classmethod
    def consumption_variance(cls, from_date, to_date, product_id=None):
        """Planned vs actual consumption report."""
        runs = ProductionRun.objects.filter(
            planned_date__gte=from_date,
            planned_date__lte=to_date,
            status='COMPLETED'
        ).prefetch_related('material_issues__raw_material', 'material_issues__packaging_material', 'material_issues__unit')
        
        if product_id:
            runs = runs.filter(product_variant_id=product_id)
        
        data = []
        for run in runs:
            for issue in run.material_issues.all():
                material = issue.raw_material or issue.packaging_material
                data.append({
                    'run_number': run.run_number,
                    'date': run.planned_date,
                    'product': run.product_variant.name,
                    'material_code': material.code if material else 'N/A',
                    'material_name': material.name if material else 'N/A',
                    'item_type': issue.get_item_type_display(),
                    'standard_qty': issue.standard_quantity,
                    'actual_qty': issue.actual_quantity,
                    'variance_qty': issue.actual_quantity - issue.standard_quantity,
                    'variance_percent': issue.consumption_variance_percent,
                    'flagged': issue.consumption_variance_flagged,
                    'unit': issue.unit.code,
                    'unit_cost': issue.unit_cost,
                    'standard_cost': issue.standard_quantity * issue.unit_cost,
                    'actual_cost': issue.total_cost,
                })
        
        return data
    
    @classmethod
    def yield_variance(cls, from_date, to_date, product_id=None):
        """Yield variance report."""
        runs = ProductionRun.objects.filter(
            planned_date__gte=from_date,
            planned_date__lte=to_date,
            status='COMPLETED'
        ).select_related('product_variant')
        
        if product_id:
            runs = runs.filter(product_variant_id=product_id)
        
        data = []
        for run in runs:
            data.append({
                'run_number': run.run_number,
                'date': run.planned_date,
                'product': run.product_variant.name,
                'expected_output': run.planned_quantity,
                'actual_output': run.good_output_quantity,
                'yield_percent': run.yield_percent,
                'yield_variance_percent': run.yield_variance_percent,
                'flagged': run.yield_variance_flagged,
                'damaged_packaging': run.damaged_packaging_quantity,
                'waste': run.waste_quantity,
            })
        
        return data
    
    @classmethod
    def wastage_report(cls, from_date, to_date, product_id=None):
        """Wastage report."""
        wastes = ProductionWaste.objects.filter(
            production_run__planned_date__gte=from_date,
            production_run__planned_date__lte=to_date
        ).select_related(
            'production_run', 'production_run__product_variant',
            'raw_material', 'packaging_material', 'product_variant', 'unit', 'recorded_by'
        )
        
        if product_id:
            wastes = wastes.filter(production_run__product_variant_id=product_id)
        
        data = []
        for waste in wastes:
            material_name = ''
            if waste.waste_type == 'RAW_MATERIAL':
                material_name = waste.raw_material.name if waste.raw_material else 'N/A'
            elif waste.waste_type == 'PACKAGING':
                material_name = waste.packaging_material.name if waste.packaging_material else 'N/A'
            elif waste.waste_type == 'FINISHED_GOOD':
                material_name = waste.product_variant.name if waste.product_variant else 'N/A'
            else:
                material_name = 'Process Loss'
            
            data.append({
                'run_number': waste.production_run.run_number,
                'date': waste.recorded_at.date(),
                'product': waste.production_run.product_variant.name,
                'waste_type': waste.get_waste_type_display(),
                'material': material_name,
                'quantity': waste.quantity,
                'unit': waste.unit.code,
                'unit_cost': waste.unit_cost,
                'total_cost': waste.total_cost,
                'reason': waste.reason,
                'recorded_by': waste.recorded_by.get_full_name() if waste.recorded_by else '',
            })
        
        return data
    
    # ==================== COSTING REPORTS ====================
    
    @classmethod
    def product_costing_report(cls):
        """Product costing report."""
        costings = ProductCosting.objects.select_related(
            'product_variant', 'product_variant__product', 'product_variant__unit'
        ).all()
        
        data = []
        for costing in costings:
            data.append({
                'product_code': costing.product_variant.code,
                'product_name': costing.product_variant.name,
                'unit': costing.product_variant.unit.code,
                'raw_material_cost': costing.raw_material_cost,
                'packaging_cost': costing.packaging_cost,
                'labour_cost': costing.labour_cost_per_packet,
                'power_gas_cost': costing.power_gas_cost_per_packet,
                'other_overhead': costing.other_overhead_per_packet,
                'total_cost': costing.total_cost_per_packet,
                'selling_price': costing.selling_price,
                'gross_contribution': costing.gross_contribution,
                'margin_percent': costing.margin_percent,
            })
        
        return data
    
    # ==================== PAYMENTS REPORTS ====================
    
    @classmethod
    def payments_collections(cls, from_date, to_date, customer_id=None):
        """Payments and collections report."""
        payments = Payment.objects.filter(
            payment_date__gte=from_date,
            payment_date__lte=to_date,
            status='POSTED'
        ).select_related('customer', 'received_by').prefetch_related('allocations__invoice').order_by('payment_date', 'payment_number')
        
        if customer_id:
            payments = payments.filter(customer_id=customer_id)
        
        data = []
        for payment in payments:
            for alloc in payment.allocations.all():
                data.append({
                    'date': payment.payment_date,
                    'payment_number': payment.payment_number,
                    'customer_code': payment.customer.code,
                    'customer_name': payment.customer.name,
                    'payment_mode': payment.get_payment_mode_display(),
                    'reference': payment.reference_number,
                    'invoice_number': alloc.invoice.invoice_number,
                    'invoice_date': alloc.invoice.date,
                    'allocated_amount': alloc.amount,
                    'payment_amount': payment.amount,
                })
            
            # Also show unallocated
            if payment.unallocated_amount > Decimal('0.01'):
                data.append({
                    'date': payment.payment_date,
                    'payment_number': payment.payment_number,
                    'customer_code': payment.customer.code,
                    'customer_name': payment.customer.name,
                    'payment_mode': payment.get_payment_mode_display(),
                    'reference': payment.reference_number,
                    'invoice_number': 'UNALLOCATED',
                    'invoice_date': None,
                    'allocated_amount': payment.unallocated_amount,
                    'payment_amount': payment.amount,
                })
        
        return data
    
    @classmethod
    def customer_outstanding(cls):
        """Customer outstanding report."""
        receivables = CustomerReceivable.objects.select_related('customer').all()
        
        data = []
        for r in receivables:
            if r.total_outstanding > Decimal('0.01'):
                ageing = r.calculate_ageing()
                data.append({
                    'customer_code': r.customer.code,
                    'customer_name': r.customer.name,
                    'customer_state': r.customer.state,
                    'total_outstanding': r.total_outstanding,
                    'ageing_0_30': ageing['buckets']['0_30'],
                    'ageing_31_60': ageing['buckets']['31_60'],
                    'ageing_61_90': ageing['buckets']['61_90'],
                    'ageing_90_plus': ageing['buckets']['90_plus'],
                    'last_invoice_date': r.last_invoice_date,
                    'last_payment_date': r.last_payment_date,
                })
        
        return data
    
    @classmethod
    def receivable_ageing(cls):
        """Receivable ageing report."""
        return cls.customer_outstanding()
    
    # ==================== EXPORT UTILITIES ====================
    
    @classmethod
    def export_csv(cls, data, filename):
        """Export data to CSV."""
        if not data:
            return b''
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        return output.getvalue().encode('utf-8')
    
    @classmethod
    def export_excel(cls, data, filename, sheet_name='Report'):
        """Export data to Excel."""
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name
        
        if not data:
            wb.save(filename)
            return
        
        # Header style
        header_font = Font(bold=True)
        header_alignment = Alignment(horizontal='center', wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Write headers
        headers = list(data[0].keys())
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header.replace('_', ' ').title())
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # Write data
        for row_idx, row_data in enumerate(data, 2):
            for col_idx, key in enumerate(headers, 1):
                value = row_data.get(key)
                if isinstance(value, Decimal):
                    value = float(value)
                elif isinstance(value, date):
                    value = value.isoformat()
                elif isinstance(value, (dict, list)):
                    value = str(value)
                
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
        
        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column].width = adjusted_width
        
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()