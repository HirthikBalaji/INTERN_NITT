# Order-to-Audit ERP System - Business Rules

## Overview

This document defines the core business rules that govern the Order-to-Audit ERP System. These rules are implemented at the database level (constraints), service layer (validation), and API level (permissions).

---

## 1. Authentication & Authorization Rules

### User Roles
| Role | Code | Description |
|------|------|-------------|
| Salesman | `SALESMAN` | Mobile order entry, own customers only |
| Factory Admin | `FACTORY_ADMIN` | Order approval, invoicing, dispatch, customer management |
| Production Supervisor | `PRODUCTION_SUPERVISOR` | Production runs, BOM, material issues, inventory |
| Accountant/Auditor | `ACCOUNTANT` | Read-only reports, GST, audit trail |
| Owner | `OWNER` | Full access, dashboard |

### Data Isolation
- **Salesmen** can only access their assigned customers (`SalesmanCustomerAssignment`)
- **Salesmen** cannot access production, purchase, or accounting modules
- **Accountants** have read-only access to all financial/inventory data
- **Production** users cannot access sales orders, invoices, or payments
- **Admins** have full access except audit log modification

### Permission Enforcement
- All permissions enforced at **backend API level** (Django REST Framework permission classes)
- Frontend hides unauthorized actions but backend is the source of truth
- Object-level permissions for customer-specific data

---

## 2. Master Data Rules

### Units of Measurement
- Base units: kg, l, pcs
- Derived units must reference a base unit with conversion factor
- Conversion: `base_quantity = quantity × conversion_factor`
- Category validation: WEIGHT, VOLUME, COUNT, PACKAGING

### Products & Variants
- Product code must be unique
- Variant code unique within product
- GST rate default 5% (configurable per product)
- HSN code required for GST compliance
- Packets per carton for packaging calculations

### Customers
- Customer code unique
- GSTIN format validation (15 chars for India)
- State determines intra/inter-state GST
- Credit limit and payment terms for ageing
- Active/inactive status for soft delete

### Suppliers
- Supplier code unique
- GSTIN for purchase GST credit
- Payment terms for ageing

### Raw & Packaging Materials
- Code unique within type
- Unit must match category (WEIGHT/VOLUME for raw, PACKAGING for packaging)
- Current average cost updated on purchase receipt (WAC)
- Reorder level for low stock alerts

### Price Lists
- Multiple price lists supported
- One default price list
- Effective date ranges
- Product prices unique per price list/variant combination

---

## 3. Inventory Engine Rules

### Ledger-Based Architecture
**Core Principle**: Stock balances are **derived** from immutable `StockMovement` records. Never directly update `InventoryItem.current_quantity`.

### Stock Movement Rules
1. Every stock change creates a `StockMovement` record
2. Quantity: positive for receipts, negative for issues
3. Movement type determines sign convention
4. Source document type + ID provides traceability
5. Batch tracking where applicable
6. Location required for all movements

### Movement Types

| Type | Category | Quantity Sign | Source Documents |
|------|----------|---------------|------------------|
| PURCHASE_RECEIPT | Receipt | + | Purchase Receipt |
| PRODUCTION_OUTPUT | Receipt | + | Production Run |
| SALES_RETURN | Receipt | + | Sales Return |
| POSITIVE_ADJUSTMENT | Receipt | + | Stock Adjustment |
| STOCK_TRANSFER_IN | Receipt | + | Stock Transfer |
| PRODUCTION_ISSUE | Issue | - | Production Run |
| SALES_DISPATCH | Issue | - | Dispatch |
| NEGATIVE_ADJUSTMENT | Issue | - | Stock Adjustment |
| STOCK_TRANSFER_OUT | Issue | - | Stock Transfer |
| WASTAGE | Issue | - | Production Waste |
| PRODUCTION_DAMAGED_PACKAGING | Issue | - | Production Output |

### Posting Rules
- Movements must be **posted** to affect stock balances
- Posting is atomic (database transaction with row locking)
- Only authorized users can post (Admin, Supervisor, Owner)
- Posted movements **cannot be modified or deleted**
- Corrections require reversal movements

### Stock Validation
- **Negative stock prevention**: Configurable via `ALLOW_NEGATIVE_STOCK` setting (default: False)
- Check at posting time: `current_quantity + movement_quantity >= 0`
- Insufficient stock raises `ValueError` with details

### Weighted Average Cost (WAC)
- Applies to RAW_MATERIAL and PACKAGING_MATERIAL
- On receipt: `new_avg = (existing_qty × existing_avg + receipt_qty × receipt_rate) / (existing_qty + receipt_qty)`
- On issue: uses current `avg_cost` at time of issue
- Finished goods: cost set at production completion (actual cost per packet)

### Batch Tracking
- Optional batch tracking per movement
- Batches created on purchase receipt or production output
- Expiry date for perishable materials
- FIFO consumption not enforced (manual batch selection)

### Stock Adjustments
- Require reason code and description
- Reasons: PHYSICAL_COUNT, DAMAGE, THEFT, EXPIRY, QUALITY_REJECTION, RECLASSIFICATION, OTHER
- Must be approved before posting
- Creates corresponding stock movements
- Full audit trail

---

## 4. BOM & Production Rules

### Bill of Materials
- Versioned per product variant
- Effective date range (`effective_from` to `effective_to`)
- Only one active BOM per variant per date
- Batch size defines standard output quantity
- Yield percent (default 100%)
- Tolerance percent (default 3%, configurable)

### BOM Items
- Raw materials and packaging materials
- Standard quantity per batch
- Unit must be compatible with material's base unit
- Optional items allowed

### Unit Conversion
- Centralized `InventoryService.convert_quantity()`
- Always convert to base unit first, then to target unit
- `base_qty = qty × from_unit.conversion_factor`
- `target_qty = base_qty / to_unit.conversion_factor`
- Never compare quantities in different units without conversion

### Production Run Workflow
1. **PLANNED** → Create run, auto-generates material issues from BOM
2. **IN_PROGRESS** → Issue actual materials (validates stock)
3. **COMPLETED** → Record actual output, calculate variances
4. **CANCELLED** → Only from PLANNED or IN_PROGRESS

### Material Issue Rules
- Actual quantity recorded per material
- Unit cost = current WAC at time of issue
- Variance % = `(actual - standard) / standard × 100`
- Flagged if `|variance%| > tolerance%` (default 3%)
- Batch selection optional but tracked

### Output Recording
- Good output, damaged packaging, waste quantities
- Cartons used recorded separately
- Yield % = `good_output / planned_quantity × 100`
- Yield variance % = `(good_output - planned) / planned × 100`
- Damaged packaging creates waste records

### Waste Recording
- Types: RAW_MATERIAL, PACKAGING, FINISHED_GOOD, PROCESS
- Quantity, unit, unit cost, reason required
- Adds to production run cost

### Variance Tolerance
- Configurable via `BOM_TOLERANCE_PERCENT` (default 3%)
- Material consumption variance flagged per item
- Yield variance flagged per run
- Flagged items appear in variance reports
- **Never** auto-adjust standard quantities to match actuals

---

## 5. Sales & Order Management Rules

### Order Lifecycle
```
DRAFT → SUBMITTED → APPROVED/REJECTED → INVOICED → DISPATCHED
                    ↘ CANCELLED
```

### Status Rules
- **DRAFT**: Salesman creating, editable
- **SUBMITTED**: Salesman submitted, awaiting admin approval
- **APPROVED**: Admin approved, ready for invoicing
- **REJECTED**: Admin rejected with reason, terminal
- **INVOICED**: GST invoice generated
- **PARTIALLY_DISPATCHED**: Some items dispatched
- **DISPATCHED**: All items dispatched
- **CANCELLED**: Cancelled before dispatch

### Approval Rules
- Only Factory Admin or Owner can approve/reject
- Stock availability checked at approval time
- **Cannot approve if insufficient FG stock** (unless backorder policy enabled)
- Rejection requires reason
- Approval creates `SalesApproval` audit record

### Invoice Generation
- Only from APPROVED orders
- One invoice per order (configurable for partial)
- GST calculated per line item
- Intra-state: CGST + SGST (half rate each)
- Inter-state: IGST (full rate)
- Financial year numbering: `INV-YYYY-YY-NNNNNN`
- Invoice posting makes it immutable
- Cancellation requires credit note workflow

### Dispatch Rules
- Only for POSTED invoices
- Reduces finished goods stock
- Partial dispatch allowed
- Creates `SALES_DISPATCH` stock movements
- Updates order status

### Sales Returns
- Against posted invoices only
- Increases finished goods stock
- Creates `SALES_RETURN` stock movements
- Credit note for financial adjustment

---

## 6. Purchase Management Rules

### Purchase Order Lifecycle
```
DRAFT → SENT → CONFIRMED → PARTIALLY_RECEIVED → RECEIVED
                      ↘ CANCELLED
```

### Receipt Rules
- Against purchase orders
- Supplier invoice reference tracked
- Creates batches for traceability
- Posting updates inventory (WAC recalculation)
- Updates material master `current_avg_cost`
- Updates PO status based on receipt completion

---

## 7. GST Calculation Rules

### Rate Structure (Default 5% for Snacks)
| Supply Type | CGST | SGST | IGST |
|-------------|------|------|------|
| Intra-state | 2.5% | 2.5% | 0% |
| Inter-state | 0% | 0% | 5% |

### Determination
- Seller state from settings (`COMPANY_STATE`, default: Tamil Nadu)
- Buyer state from customer master
- Place of supply = buyer state (for goods)
- Intra if seller_state == buyer_state

### Calculation
Per line item:
```
discount = qty × unit_price × discount% / 100
taxable = qty × unit_price - discount
cgst = taxable × cgst_rate / 100
sgst = taxable × sgst_rate / 100
igst = taxable × igst_rate / 100
total = taxable + cgst + sgst + igst
```

### Rounding
- Line-level rounding to 2 decimals (`ROUND_HALF_UP`)
- Invoice totals = sum of rounded line amounts
- Configurable via `GST_ROUNDING_METHOD` and `GST_ROUNDING_PRECISION`

### Financial Year
- April 1 to March 31
- Invoice numbering resets each FY
- Format: `INV-2024-25-000001`

### GSTR-1/3B Reports
- Structured data for government filing
- Not filed automatically (manual process)
- B2B, B2C, Export separation
- HSN-wise summary

---

## 8. Payments & Receivables Rules

### Payment Recording
- Modes: CASH, CHEQUE, BANK_TRANSFER, UPI, CARD, OTHER
- Reference number for traceability
- Unallocated amount = payment amount initially
- Posting makes payment immutable

### Allocation Rules
- Manual or FIFO auto-allocation
- Cannot allocate more than invoice outstanding
- Cannot allocate more than payment unallocated
- Creates `PaymentAllocation` records
- Updates `CustomerReceivable` balance

### Outstanding Calculation
```
Outstanding = Σ(Invoice.total - Σ(Allocations)) for posted invoices
```

### Ageing Buckets
| Bucket | Days |
|--------|------|
| Current | 0-30 |
| 31-60 | 31-60 |
| 61-90 | 61-90 |
| 90+ | >90 |

Based on invoice due date vs today.

### Customer Receivable
- One per customer (OneToOne)
- Auto-refreshed on payment/allocation
- Tracks last invoice/payment dates

---

## 9. Costing Rules

### Production Run Costing
```
Total Cost = Raw Material Cost + Packaging Cost + Labour + Power/Gas + Other Overhead + Waste Cost
Cost per Packet = Total Cost / Good Output Quantity
```

### Cost Components
- **Raw Material**: Actual consumption × WAC at issue time
- **Packaging**: Actual consumption × WAC at issue time
- **Labour**: Direct allocation to run
- **Power/Gas**: Direct allocation to run
- **Other Overhead**: Direct allocation to run
- **Waste**: Recorded waste × unit cost

### Product Costing
- Updated from latest completed production run
- Selling price set manually
- Gross Contribution = Selling Price - Cost per Packet
- Margin % = Gross Contribution / Selling Price × 100

### BOM vs Actual Comparison
- Theoretical cost from BOM standard quantities × current WAC
- Actual cost from production run costing
- Variance analysis for continuous improvement

---

## 10. Audit & Compliance Rules

### Audit Log Requirements
Every critical operation must log:
- User, action, entity type, entity ID
- Previous and new values (JSON)
- Changed fields list
- Source document reference
- Reason (for adjustments/corrections)
- Timestamp, IP, user agent

### Audited Actions
- CREATE, UPDATE, DELETE
- APPROVE, REJECT, POST, CANCEL, REVERSE
- ALLOCATE, ADJUST
- LOGIN, LOGOUT, EXPORT, PRINT

### Audited Entities
All master data, transactions, and configuration:
- USER, CUSTOMER, SUPPLIER, PRODUCT, VARIANT
- RAW_MATERIAL, PACKAGING_MATERIAL, BOM
- SALES_ORDER, INVOICE, DISPATCH, RETURN
- PURCHASE_ORDER, PURCHASE_RECEIPT
- PRODUCTION_RUN, STOCK_MOVEMENT, STOCK_ADJUSTMENT
- PAYMENT, PAYMENT_ALLOCATION, EXPENSE, COST_ALLOCATION

### Business Events
High-level timeline for management:
- ORDER_RECEIVED, ORDER_APPROVED, ORDER_REJECTED
- INVOICE_GENERATED, INVOICE_POSTED, DISPATCH_CREATED
- PAYMENT_RECEIVED, PURCHASE_RECEIVED
- PRODUCTION_STARTED, PRODUCTION_COMPLETED
- STOCK_LOW, VARIANCE_EXCEEDED

### Document Revisions
Track changes to critical documents:
- BOM versions
- Price lists
- Customer credit limits
- Payment terms

### Immutable Posted Data
- Posted stock movements cannot be modified
- Posted invoices cannot be modified (cancel + credit note)
- Posted payments cannot be modified (cancel + reverse)
- Posted production runs cannot be modified

---

## 11. Configuration Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `ALLOW_NEGATIVE_STOCK` | False | Allow stock to go negative |
| `BOM_TOLERANCE_PERCENT` | 3 | Variance tolerance for flagging |
| `GST_ROUNDING_METHOD` | nearest | Rounding: nearest, up, down |
| `GST_ROUNDING_PRECISION` | 2 | Decimal places for GST |
| `COMPANY_GSTIN` | - | Company GSTIN |
| `COMPANY_STATE` | Tamil Nadu | Company state for GST |
| `DEFAULT_GST_RATE` | 5 | Default GST rate % |

---

## 12. Benchmark Scenario Validation Rules

The following are authoritative expected results for the mandatory benchmark:

| Check | Expected Value |
|-------|----------------|
| Flour closing stock | 120 kg |
| Oil closing stock | 19.5 L |
| Pouches closing stock | 306 pcs |
| FG after production | 238 packets |
| FG after Retailer A dispatch | 88 packets |
| Yield variance | -6% |
| Oil consumption variance | +5% |
| Retailer A taxable | ₹7,500 |
| Retailer A CGST | ₹187.50 |
| Retailer A SGST | ₹187.50 |
| Retailer A invoice total | ₹7,875 |
| Retailer A outstanding | ₹3,875 |
| Distributor B shortage | 32 packets |
| Flour WAC after purchase | ₹43.125/kg |
| Production cost/packet | ~₹31.14 |

### Packaging Discrepancy Note
Benchmark specifies 9 cartons × 20 packets = 180 capacity, but 188 good packets produced.
- System records 9 cartons used (as specified)
- Pouch consumption = 188 good + 6 damaged = 194
- 8 packets have no carton (documented discrepancy)
- Flagged in reports and demo

---

*These business rules are implemented in the codebase through database constraints, service layer validation, API permissions, and automated tests.*