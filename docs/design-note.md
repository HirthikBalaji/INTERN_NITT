# Order-to-Audit ERP System - Design Note

## Executive Summary

This document describes the core architectural decisions, algorithms, and business logic implementations for the Order-to-Audit ERP System. The system implements a complete manufacturing ERP for a South Indian packaged-food manufacturer with two primary workflows: Sales Loop and Production Loop, both operating on a shared ledger-based inventory system.

---

## 1. Stock Ledger Architecture

### Design Principle: Immutable Ledger

The inventory system uses a **ledger-based architecture** where `StockMovement` is the single source of truth. Materialized balances in `InventoryItem` are derived and cached for performance.

```
┌─────────────────────────────────────────────────────────────────┐
│                    STOCK MOVEMENT (Source of Truth)             │
├─────────────────────────────────────────────────────────────────┤
│  movement_number  │  date  │  type  │  qty  │  source_doc  │... │
├─────────────────────────────────────────────────────────────────┤
│  PURCHASE_RECEIPT │  +qty  │  RAW   │  60kg │  PR-000001   │    │
│  PRODUCTION_ISSUE │  -qty  │  RAW   │ -40kg │  PRN-000001  │    │
│  PRODUCTION_OUTPUT│  +qty  │  FG    │ 188pkt│  PRN-000001  │    │
│  SALES_DISPATCH   │  -qty  │  FG    │-150pkt│  DSP-000001  │    │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                 INVENTORY ITEM (Materialized Balance)           │
├─────────────────────────────────────────────────────────────────┤
│  item_type  │  reference  │  location  │  current_qty  │ value │
├─────────────────────────────────────────────────────────────────┤
│  RAW        │  Flour      │  MAIN      │  120 kg       │ ₹5,175│
│  FG         │  Murukku200g│  MAIN      │  88 pkt       │ ₹2,740│
└─────────────────────────────────────────────────────────────────┘
```

### Key Properties

1. **Every stock change creates a movement** - No direct balance updates
2. **Source document traceability** - Each movement links to originating document
3. **Atomic posting** - `InventoryService.post_movement()` uses `select_for_update()`
4. **Negative stock prevention** - Configurable via `ALLOW_NEGATIVE_STOCK` setting
5. **Reversal workflow** - Corrections create opposite movements, never modify posted ones

### Movement Types

| Category | Types | Quantity Sign |
|----------|-------|---------------|
| Receipts | PURCHASE_RECEIPT, PRODUCTION_OUTPUT, SALES_RETURN, POSITIVE_ADJUSTMENT, STOCK_TRANSFER_IN | Positive |
| Issues | PRODUCTION_ISSUE, SALES_DISPATCH, NEGATIVE_ADJUSTMENT, STOCK_TRANSFER_OUT, WASTAGE, PRODUCTION_DAMAGED_PACKAGING | Negative |

---

## 2. BOM Consumption Methodology

### Structure

```
BillOfMaterials (v1, active, effective_from)
├── batch_size: 200 packets
├── batch_unit: pkt
├── yield_percent: 100%
├── tolerance_percent: 3%
└── BOMItems
    ├── RAW_MATERIAL: Flour, 40 kg, kg
    ├── RAW_MATERIAL: Cooking Oil, 10 l, l
    ├── RAW_MATERIAL: Salt & Spice Mix, 1.2 kg, kg
    ├── PACKAGING_MATERIAL: 200g Pouch, 200 pcs, pcs
    └── PACKAGING_MATERIAL: Carton, 10 ctn, ctn
```

### Standard Consumption Calculation

For a production quantity `Q`, standard consumption for each BOM item:

```
standard_qty = BOM_item.quantity × (Q / BOM.batch_size)
```

**Example**: For 200 packets Murukku (1 batch):
- Flour: 40 × (200/200) = 40 kg
- Oil: 10 × (200/200) = 10 l
- Spice: 1.2 × (200/200) = 1.2 kg
- Pouches: 200 × (200/200) = 200 pcs
- Cartons: 10 × (200/200) = 10 ctn

### Versioning

- BOMs are versioned per product variant
- Historical production runs retain their BOM snapshot
- `effective_from` / `effective_to` for date-based activation
- `get_active_bom(product_variant, date)` resolves correct version

---

## 3. Variance Calculations

### Yield Variance

```
yield_variance_% = ((actual_good_output - expected_output) / expected_output) × 100
```

**Benchmark**: Expected 200, Actual 188 → Variance = -6% (Flagged: exceeds 3% tolerance)

### Material Consumption Variance

For each material issue:
```
consumption_variance_% = ((actual_qty - standard_qty) / standard_qty) × 100
```

**Benchmark**: Oil standard 10L, actual 10.5L → Variance = +5% (Flagged: exceeds 3% tolerance)

**Sign Convention**:
- Positive variance = excess consumption (unfavorable for materials)
- Negative variance = savings (favorable for materials)
- Negative yield variance = underperformance (unfavorable)

### Tolerance Configuration

- Configurable via `BOM_TOLERANCE_PERCENT` setting (default 3%)
- Flagged variances appear in variance reports
- Never auto-adjust standard quantities to match actuals

---

## 4. Inventory Valuation Method

### Weighted Average Cost (WAC)

The system uses **perpetual weighted average** for raw materials and packaging materials.

#### On Purchase Receipt:
```
new_avg_cost = (existing_qty × existing_avg_cost + receipt_qty × receipt_rate) 
               / (existing_qty + receipt_qty)
```

**Benchmark Calculation - Flour**:
- Opening: 100 kg @ ₹42.00/kg = ₹4,200
- Purchase: 60 kg @ ₹45.00/kg = ₹2,700
- New Avg = (100×42 + 60×45) / 160 = ₹43.125/kg

#### On Production Issue:
- Materials issued at **current weighted average cost**
- Cost captured in `ProductionMaterialIssue.unit_cost`
- Total material cost = Σ(actual_qty × unit_cost)

#### On Finished Goods Output:
- FG cost calculated **after** production completion
- `cost_per_packet = total_production_cost / good_output`
- Applied retroactively to FG stock movement

### Finished Goods Valuation

FG uses **actual production cost per packet** from the producing run:
1. Production completes → `ProductionService.calculate_production_cost()`
2. Computes total cost including materials, labour, power, waste
3. Updates `ProductionRun.cost_per_packet`
4. Updates FG `StockMovement.unit_cost` and `InventoryItem.avg_cost`

---

## 5. Costing Methodology

### Production Run Cost Components

```
Total Production Cost = 
  Raw Material Cost (actual consumption × WAC)
+ Packaging Material Cost (actual consumption × WAC)
+ Labour Cost (direct allocation to run)
+ Power/Gas Cost (direct allocation to run)
+ Other Overhead (allocated to run)
+ Waste Cost (recorded wastage × unit cost)
```

### Cost Per Good Packet

```
cost_per_packet = Total Production Cost / Actual Good Output
```

**Benchmark**:
- Flour: 40 kg × ₹43.125 = ₹1,725.00
- Oil: 10.5 L × ₹140.00 = ₹1,470.00
- Spice: 1.2 kg × ₹200.00 = ₹240.00
- Pouches: 194 × ₹2.50 = ₹485.00 (188 good + 6 damaged)
- Cartons: 9 × ₹15.00 = ₹135.00
- Labour: ₹1,200.00
- Power/Gas: ₹600.00
- **Total**: ₹5,855.00
- **Cost/Packet**: ₹5,855 / 188 = **₹31.1436**

### Gross Contribution & Margin

```
gross_contribution = selling_price - cost_per_packet
margin_% = (gross_contribution / selling_price) × 100
```

**Benchmark**: Selling Price ₹50, Cost ₹31.14
- Gross Contribution: ₹18.86/packet
- Margin: 37.72%

> **Note**: Gross contribution ≠ net profit. Overheads (rent, admin, marketing) not included.

---

## 6. GST Calculation

### Rate Structure (Benchmark: 5% GST on Snacks)

| Supply Type | CGST | SGST | IGST |
|-------------|------|------|------|
| Intra-state (TN → TN) | 2.5% | 2.5% | 0% |
| Inter-state (TN → KA) | 0% | 0% | 5% |

### Calculation Per Invoice Line

```
taxable_amount = (quantity × unit_price) - discount_amount

if intra_state:
    cgst = taxable_amount × (gst_rate / 2) / 100
    sgst = taxable_amount × (gst_rate / 2) / 100
    igst = 0
else:
    cgst = 0
    sgst = 0
    igst = taxable_amount × gst_rate / 100
```

### Rounding Policy

- Line-level rounding to 2 decimals (`ROUND_HALF_UP`)
- Invoice totals = sum of rounded line amounts
- Configurable via `GST_ROUNDING_METHOD` and `GST_ROUNDING_PRECISION`

### Financial Year Numbering

- FY: April 1 - March 31
- Format: `INV-2024-25-000001`
- Auto-resets each financial year

---

## 7. Key Algorithms

### Stock Availability Check (Sales Approval)

```python
def _check_stock_availability(order):
    for item in order.items:
        inv = InventoryItem.objects.filter(
            item_type='FINISHED_GOOD',
            product_variant=item.product_variant,
            location=default_location
        ).first()
        available = inv.current_quantity if inv else 0
        if available < item.quantity:
            return False
    return True
```

### FIFO Payment Allocation

```python
def auto_allocate_payment(payment):
    invoices = Invoice.objects.filter(
        customer=payment.customer,
        status='POSTED'
    ).order_by('due_date', 'date')
    
    for invoice in invoices:
        outstanding = invoice.total_amount - allocated_sum
        alloc = min(remaining_payment, outstanding)
        create_allocation(payment, invoice, alloc)
```

### Production Material Availability

```python
def check_material_availability(requirements, location):
    for req in requirements:
        inv = InventoryItem.objects.filter(
            item_type=req.item_type,
            raw_material=req.material,  # or packaging_material
            location=location
        ).first()
        available = inv.current_quantity if inv else 0
        if available < req.standard_quantity:
            shortages.append(...)
    return {available: len(shortages) == 0, shortages: [...]}
```

---

## 8. Transaction Boundaries

### Atomic Operations (single DB transaction)

1. **Order Approval** - Status change + approval record + stock check
2. **Invoice Generation** - Invoice + items + order status update
3. **Dispatch** - Dispatch + items + stock movements (FG reduction)
4. **Purchase Receipt Posting** - Receipt + items + stock movements (RM/PKG increase) + WAC update
5. **Production Material Issue** - Issues + stock movements (RM/PKG reduction)
6. **Production Output** - Output + stock movement (FG increase) + waste records
6. **Payment Posting** - Payment + customer receivable refresh
7. **Payment Allocation** - Allocations + payment unallocated update + receivable refresh
8. **Stock Adjustment** - Adjustment + lines + stock movements

### Cross-Module Dependencies

| Operation | Modules Involved |
|-----------|-----------------|
| Sales Approval | sales, inventory |
| Dispatch | sales, inventory |
| Purchase Receipt | purchases, inventory, masters (WAC) |
| Production Issue | production, inventory |
| Production Output | production, inventory, costing |
| Payment Allocation | payments, sales, masters (receivable) |

---

## 9. Benchmark Scenario Validation

The system includes a complete automated benchmark test that executes:

1. **Purchase**: 60 kg Flour @ ₹45/kg → Stock: Flour 160 kg, WAC ₹43.125
2. **Production Run**: 200 pkt planned
   - Issues: Flour 40kg, Oil 10.5L, Spice 1.2kg, Pouches 200, Cartons 10
   - Output: 188 good, 6 damaged pouches, 9 cartons
   - Variances: Yield -6% (flagged), Oil +5% (flagged)
3. **Sales Order A**: Retailer A (TN) 150 pkt → Approved → Invoiced → Dispatched
   - Invoice: Taxable ₹7,500, CGST ₹187.50, SGST ₹187.50, Total ₹7,875
   - Stock after: 88 pkt FG
4. **Sales Order B**: Distributor B (KA) 120 pkt → Stock shortage (88 available)
5. **Payment**: ₹4,000 from Retailer A → Outstanding ₹3,875
6. **Costing**: Labour ₹1,200, Power ₹600 → Cost/pkt ₹31.14

### Expected Closing Stocks (Verified by Tests)

| Item | Opening | Receipts | Issues | Dispatch | Closing |
|------|---------|----------|--------|----------|---------|
| Flour | 100 kg | +60 kg | -40 kg | - | **120 kg** |
| Oil | 30 L | - | -10.5 L | - | **19.5 L** |
| Spice | 5 kg | - | -1.2 kg | - | **3.8 kg** |
| Pouches | 500 | - | -194 (188+6) | - | **306** |
| Cartons | 30 | - | -9 | - | **21** |
| FG Murukku | 50 | +188 | - | -150 | **88** |

### Packaging Discrepancy Note

**Benchmark Specifies**: 9 cartons × 20 pkt = 180 pkt capacity, but 188 good packets produced.

This is an **intentional data discrepancy** in the benchmark to test:
- System records actual cartons used (9)
- Pouch consumption = good + damaged = 194
- 8 packets have no carton (loose/bulk)
- Flagged in reports, documented in README

---

## 10. Assumptions & Limitations

### Assumptions
1. Single warehouse location (MAIN) for benchmark
2. GST rate fixed at 5% for all snack products
3. Company state: Tamil Nadu
4. Weighted average cost for all materials
5. Labour and power costs directly allocated per run
6. No WIP inventory modeling (simplified)
7. No quality control / inspection workflow
8. No multi-currency support

### Known Limitations
1. **No GST Portal Integration** - Reports structured for GSTR-1/3B but not filed
2. **No Bank Reconciliation** - Payments recorded but not matched to bank statements
3. **No Payroll Integration** - Labour cost manual entry
4. **Single Price List per Order** - No tiered pricing per customer
5. **No Expiry Management** - Batch expiry tracked but not enforced
6. **No Multi-location Transfers** - StockTransfer movement types exist but no UI
7. **No Budget/Forecasting** - Actuals only
8. **Packaging Discrepancy** - Carton capacity vs actual packets not validated

---

## 11. Extensibility Points

1. **New Movement Types** - Add to `MOVEMENT_TYPE_CHOICES` + reversal mapping
2. **Custom Reports** - Extend `ReportDefinition.REPORT_TYPE_CHOICES`
3. **Additional Cost Components** - Add to `Expense.CATEGORY_CHOICES`
4. **New GST Rates** - Add `GSTRate` records with date ranges
5. **New Units** - Add `UnitOfMeasurement` with base unit conversion
6. **Workflow States** - Extend status enums in respective models
7. **Audit Events** - Add to `BusinessEvent.EVENT_TYPE_CHOICES`

---

*This design note captures the essential algorithms and architectural decisions. Refer to `architecture.md` and `database-design.md` for structural details.*