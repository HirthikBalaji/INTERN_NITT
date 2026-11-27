# GST app services
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum, Q
from apps.sales.models import Invoice, InvoiceItem
from apps.purchases.models import PurchaseReceipt, PurchaseReceiptItem
from .models import GSTRate


class GSTService:
    """GST calculation and reporting service."""
    
    # Default rates for snacks (benchmark)
    DEFAULT_CGST = Decimal('2.50')
    DEFAULT_SGST = Decimal('2.50')
    DEFAULT_IGST = Decimal('5.00')
    
    @classmethod
    def get_gst_rates_for_hsn(cls, hsn_code: str, date=None) -> dict:
        """Get GST rates for an HSN code."""
        if date is None:
            from django.utils import timezone
            date = timezone.now().date()
        
        rate = GSTRate.objects.filter(
            hsn_code=hsn_code,
            is_active=True,
            effective_from__lte=date,
        ).filter(
            Q(effective_to__isnull=True) | Q(effective_to__gte=date)
        ).first()
        
        if rate:
            return {
                'cgst': rate.cgst_rate,
                'sgst': rate.sgst_rate,
                'igst': rate.igst_rate,
            }
        
        # Default for snacks
        return {
            'cgst': cls.DEFAULT_CGST,
            'sgst': cls.DEFAULT_SGST,
            'igst': cls.DEFAULT_IGST,
        }
    
    @classmethod
    def calculate_line_gst(cls, taxable_amount: Decimal, gst_rate: Decimal, is_intra_state: bool) -> dict:
        """Calculate GST for a single line item."""
        if is_intra_state:
            cgst_rate = gst_rate / 2
            sgst_rate = gst_rate / 2
            igst_rate = Decimal('0')
        else:
            cgst_rate = Decimal('0')
            sgst_rate = Decimal('0')
            igst_rate = gst_rate
        
        cgst_amount = (taxable_amount * cgst_rate / 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        sgst_amount = (taxable_amount * sgst_rate / 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        igst_amount = (taxable_amount * igst_rate / 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        return {
            'cgst_rate': cgst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'sgst_rate': sgst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'igst_rate': igst_rate.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'cgst_amount': cgst_amount,
            'sgst_amount': sgst_amount,
            'igst_amount': igst_amount,
            'total_tax': cgst_amount + sgst_amount + igst_amount,
        }
    
    @classmethod
    def calculate_invoice_gst(cls, invoice: Invoice) -> dict:
        """Calculate complete GST breakdown for an invoice."""
        items = invoice.items.all()
        
        cgst_total = Decimal('0')
        sgst_total = Decimal('0')
        igst_total = Decimal('0')
        
        for item in items:
            cgst_total += item.cgst_amount
            sgst_total += item.sgst_amount
            igst_total += item.igst_amount
        
        return {
            'taxable_amount': invoice.subtotal,
            'cgst_amount': cgst_total,
            'sgst_amount': sgst_total,
            'igst_amount': igst_total,
            'total_tax': cgst_total + sgst_total + igst_total,
            'total_amount': invoice.subtotal + cgst_total + sgst_total + igst_total,
            'is_intra_state': invoice.is_intra_state,
        }
    
    @classmethod
    def get_gstr1_data(cls, financial_year: str, period: str = None) -> dict:
        """Generate GSTR-1 data for outward supplies."""
        from django.db.models import Sum
        
        invoices = Invoice.objects.filter(
            financial_year=financial_year,
            status='POSTED'
        )
        
        if period:
            invoices = invoices.filter(date__month=int(period.split('-')[1]) if '-' in period else None)
        
        # B2B invoices (with GSTIN)
        b2b_invoices = invoices.filter(buyer_gstin__isnull=False).exclude(buyer_gstin='')
        
        # B2C invoices (without GSTIN)
        b2c_invoices = invoices.filter(Q(buyer_gstin__isnull=True) | Q(buyer_gstin=''))
        
        # Export invoices
        export_invoices = invoices.filter(invoice_type='EXPORT_INVOICE')
        
        # Credit/Debit notes
        # Would need separate models
        
        data = {
            'financial_year': financial_year,
            'period': period,
            'b2b': [],
            'b2c': [],
            'export': [],
            'summary': {
                'total_invoices': invoices.count(),
                'total_taxable': Decimal('0'),
                'total_cgst': Decimal('0'),
                'total_sgst': Decimal('0'),
                'total_igst': Decimal('0'),
            }
        }
        
        for inv in invoices:
            inv_data = {
                'invoice_number': inv.invoice_number,
                'date': inv.date.isoformat(),
                'buyer_gstin': inv.buyer_gstin,
                'buyer_name': inv.buyer_name,
                'buyer_state': inv.buyer_state,
                'place_of_supply': inv.place_of_supply,
                'taxable_amount': float(inv.subtotal),
                'cgst': float(inv.cgst_amount),
                'sgst': float(inv.sgst_amount),
                'igst': float(inv.igst_amount),
                'total': float(inv.total_amount),
            }
            
            data['summary']['total_taxable'] += inv.subtotal
            data['summary']['total_cgst'] += inv.cgst_amount
            data['summary']['total_sgst'] += inv.sgst_amount
            data['summary']['total_igst'] += inv.igst_amount
            
            if inv.invoice_type == 'EXPORT_INVOICE':
                data['export'].append(inv_data)
            elif inv.buyer_gstin:
                data['b2b'].append(inv_data)
            else:
                data['b2c'].append(inv_data)
        
        # Convert summary to float
        for key in ['total_taxable', 'total_cgst', 'total_sgst', 'total_igst']:
            data['summary'][key] = float(data['summary'][key])
        
        return data
    
    @classmethod
    def get_gstr3b_data(cls, financial_year: str, period: str) -> dict:
        """Generate GSTR-3B summary data."""
        # Outward supplies
        outward = cls.get_gstr1_data(financial_year, period)
        
        # Inward supplies (purchases)
        receipts = PurchaseReceipt.objects.filter(
            receipt_date__year=int(financial_year.split('-')[0]) if period else None,
            status='POSTED'
        )
        
        if period and '-' in period:
            month = int(period.split('-')[1])
            receipts = receipts.filter(receipt_date__month=month)
        
        inward_taxable = Decimal('0')
        inward_cgst = Decimal('0')
        inward_sgst = Decimal('0')
        inward_igst = Decimal('0')
        
        for receipt in receipts:
            for item in receipt.items.all():
                inward_taxable += item.taxable_amount
                # Calculate tax breakdown for purchase
                is_intra = receipt.supplier.state == 'Tamil Nadu'  # Company state
                if is_intra:
                    inward_cgst += (item.taxable_amount * item.gst_rate / 2 / 100).quantize(Decimal('0.01'))
                    inward_sgst += (item.taxable_amount * item.gst_rate / 2 / 100).quantize(Decimal('0.01'))
                else:
                    inward_igst += (item.taxable_amount * item.gst_rate / 100).quantize(Decimal('0.01'))
        
        return {
            'financial_year': financial_year,
            'period': period,
            'outward': {
                'taxable': float(outward['summary']['total_taxable']),
                'cgst': float(outward['summary']['total_cgst']),
                'sgst': float(outward['summary']['total_sgst']),
                'igst': float(outward['summary']['total_igst']),
            },
            'inward': {
                'taxable': float(inward_taxable),
                'cgst': float(inward_cgst),
                'sgst': float(inward_sgst),
                'igst': float(inward_igst),
            },
            'itc_eligible': {
                'cgst': float(inward_cgst),
                'sgst': float(inward_sgst),
                'igst': float(inward_igst),
            },
            'tax_payable': {
                'cgst': float(max(Decimal('0'), outward['summary']['total_cgst'] - inward_cgst)),
                'sgst': float(max(Decimal('0'), outward['summary']['total_sgst'] - inward_sgst)),
                'igst': float(max(Decimal('0'), outward['summary']['total_igst'] - inward_igst)),
            },
        }
    
    @classmethod
    def round_amount(cls, amount: Decimal, precision: int = 2) -> Decimal:
        """Round amount to specified precision using banker's rounding."""
        quantize_str = '0.' + '0' * precision
        return amount.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)