# Order-to-Audit ERP System - Demo Script

## 8-Minute Demonstration Plan

This script follows the exact mandatory benchmark sequence from the requirements.

---

### Pre-Demo Setup (Before Recording)

1. Start application: `docker-compose up -d`
2. Run migrations: `docker-compose exec backend python manage.py migrate`
3. Seed data: `docker-compose exec backend python manage.py seed_benchmark`
4. Open browser to `http://localhost:3000`
5. Have two browser windows ready: one for Salesman A, one for Admin

---

### Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | demo123 |
| Salesman A | salesman_a | demo123 |
| Salesman B | salesman_b | demo123 |
| Supervisor | supervisor | demo123 |
| Accountant | accountant | demo123 |
| Owner | owner | demo123 |

---

## Minute 0:00 - 0:30 | Introduction & Login

**Narration**: "This is the Order-to-Audit ERP System for NIT Snacks, a South Indian packaged-food manufacturer. I'll demonstrate the complete benchmark workflow connecting sales and production loops through a shared inventory system."

**Actions**:
1. Show login screen
2. Login as **Admin** (admin/demo123)
3. Show Owner Dashboard - highlight key metrics
4. Navigate to Inventory → Stock Summary to show opening balances

**Key Points**:
- Role-based access control (5 roles)
- Opening stock visible: Flour 100kg, Oil 30L, Spice 5kg, Pouches 500, Cartons 30, FG 50 packets

---

## Minute 0:30 - 1:30 | Purchase Receipt (Step 1)

**Narration**: "First, we record a purchase receipt for 60kg flour at ₹45/kg, which updates the weighted average cost."

**Actions**:
1. Go to Purchases → Purchase Receipts
2. Create new receipt for Supplier "Quality Flours & Oils Ltd"
3. Add item: Flour, 60 kg, ₹45/kg
4. Post the receipt
5. Show Inventory → Raw Material Stock - Flour now 160kg, WAC ₹43.125

**Key Points**:
- Automatic weighted average cost calculation
- Stock movement created with source document traceability
- Raw material master cost updated

---

## Minute 1:30 - 3:00 | Production Run (Steps 2-3)

**Narration**: "Now the production supervisor creates a production run for Murukku 200g. The system loads the BOM, calculates requirements, and validates stock availability."

**Actions**:
1. Logout, login as **Supervisor** (supervisor/demo123)
2. Go to Production → Production Runs
3. Create new run: Murukku 200g, 200 packets planned
4. Show BOM loaded with standard quantities
5. Check material availability - all green
6. Start run → Issue Materials
   - Flour: 40 kg (standard)
   - Oil: 10.5 L (actual, 0.5L over standard)
   - Spice: 1.2 kg (standard)
   - Pouches: 200, Cartons: 10
7. Record Output: 188 good, 6 damaged pouches, 9 cartons
8. Show Variance Report:
   - Yield: -6% (FLAGGED - exceeds 3%)
   - Oil consumption: +5% (FLAGGED)
9. Complete run → Calculate Costing
10. Show Cost Breakdown: ₹5,855 total, ₹31.14/packet

**Key Points**:
- BOM versioning and automatic requirement calculation
- Actual vs standard tracking with variance flagging
- Damaged packaging recorded as waste
- Cost includes materials, labour, power, waste
- Packaging discrepancy: 9 cartons × 20 = 180 capacity vs 188 packets

---

## Minute 3:00 - 4:00 | Salesman A Order (Step 4)

**Narration**: "Salesman A creates an order for Retailer A in Tamil Nadu."

**Actions**:
1. Open second browser/incognito window
2. Login as **Salesman A** (salesman_a/demo123)
3. Show mobile-friendly dashboard
4. Create Order → Select Retailer A
5. Add Murukku 200g × 150 packets
6. Show price ₹50, total ₹7,500 + GST
7. Submit order
8. Show order status: SUBMITTED

**Key Points**:
- Mobile-first responsive UI
- Salesman only sees assigned customers
- Price from price list, GST auto-calculated
- Order goes to admin for approval

---

## Minute 4:00 - 5:00 | Admin Approval & Dispatch (Step 5)

**Narration**: "Admin reviews the order, checks stock availability, approves, generates GST invoice, and records dispatch."

**Actions** (in Admin browser):
1. Go to Sales → Orders → Pending Approval
2. Open Salesman A's order
3. Show stock check: 238 packets available (50 opening + 188 produced)
4. Approve order
5. Generate Invoice
6. Show GST breakdown:
   - Intra-state (TN→TN): CGST 2.5% + SGST 2.5%
   - Taxable: ₹7,500, CGST: ₹187.50, SGST: ₹187.50
   - Total: ₹7,875
7. Create Dispatch for 150 packets
8. Show Inventory → Finished Goods Stock: now 88 packets

**Key Points**:
- Stock validation prevents overselling
- Intra-state GST calculation
- Dispatch reduces FG inventory via stock movement
- Invoice posted, immutable

---

## Minute 5:00 - 5:30 | Salesman B Order - Stock Shortage (Step 6)

**Narration**: "Salesman B tries to order 120 packets for Distributor B in Karnataka, but only 88 packets are available."

**Actions** (in Salesman B browser):
1. Login as **Salesman B** (salesman_b/demo123)
2. Create Order → Select Distributor B
3. Add Murukku 200g × 120 packets
4. Submit order
5. Back in Admin: Order appears but cannot be fully dispatched
6. Show shortage: 120 requested, 88 available → 32 packet shortage
7. Explain inter-state would be IGST 5%

**Key Points**:
- Real-time stock availability check
- System prevents silent overselling
- Inter-state tax determination (IGST)
- Salesman B only sees their assigned customer

---

## Minute 5:30 - 6:00 | Payment Recording (Step 7)

**Narration**: "Recording ₹4,000 payment from Retailer A with automatic allocation."

**Actions** (Admin):
1. Go to Payments → Payments
2. Create payment: Retailer A, ₹4,000, Bank Transfer
3. Post payment
4. Auto-allocate (FIFO)
5. Show Customer Receivable:
   - Invoice: ₹7,875
   - Payment: ₹4,000
   - Outstanding: ₹3,875
6. Show Ageing: 0-30 days bucket

**Key Points**:
- FIFO auto-allocation to oldest invoices
- Outstanding balance auto-calculated
- Receivable ageing buckets

---

## Minute 6:00 - 6:30 | Production Costing Review (Step 8)

**Narration**: "Review the production costing with all components broken down."

**Actions** (Supervisor or Admin):
1. Go to Costing → Production Run Costing
2. Open the Murukku run
3. Show detailed breakdown:
   - Raw Materials: ₹3,435 (Flour ₹1,725, Oil ₹1,470, Spice ₹240)
   - Packaging: ₹620 (Pouches ₹485, Cartons ₹135)
   - Labour: ₹1,200
   - Power/Gas: ₹600
   - Total: ₹5,855
   - Cost/Packet: ₹31.14
4. Show Product Costing: Margin 37.7% at ₹50 selling price

**Key Points**:
- Complete cost transparency
- Per-packet costing for pricing decisions
- BOM vs actual comparison available

---

## Minute 6:30 - 7:30 | Reports & Audit Trail (Step 9)

**Narration**: "Generate key reports and show audit trail for traceability."

**Actions** (Accountant - accountant/demo123):
1. Login as Accountant
2. Go to Reports → Generate
3. Show key reports:
   - Sales Register (with GST)
   - Stock Ledger (Flour - trace from opening to current)
   - Production Register (with variances)
   - Customer Outstanding with Ageing
   - GST Outward Summary (Intra/Inter state)
4. Export to Excel/CSV
5. Go to Audit → Audit Logs
6. Filter by entity: Sales Order, show full history
7. Show Business Events timeline

**Key Points**:
- 17 report types with filters
- Export to CSV, Excel, PDF
- Complete audit trail for every transaction
- Business event timeline for management

---

## Minute 7:30 - 8:00 | Summary & Technical Highlights

**Narration**: "Let me summarize the key technical achievements."

**Show on Screen** (quick slides or dashboard):
1. **Architecture**: Modular monolith, 11 Django apps
2. **Inventory**: Ledger-based, immutable, WAC valuation
3. **BOM**: Versioned, unit-conversion aware, variance flagging
4. **Production**: Actual vs standard, waste tracking, costing
5. **Sales**: Mobile-first, approval workflow, GST compliance
6. **Payments**: FIFO allocation, ageing, receivables
6. **Reports**: 17 types, multi-format export
7. **Audit**: Complete trail, business events, document revisions
8. **Deployment**: Docker Compose, Nginx, production-ready

**Benchmark Results Verification**:
| Metric | Expected | Actual | ✓ |
|--------|----------|--------|---|
| Flour Closing | 120 kg | 120 kg | ✓ |
| Oil Closing | 19.5 L | 19.5 L | ✓ |
| Pouches Closing | 306 | 306 | ✓ |
| FG After Production | 238 | 238 | ✓ |
| FG After Dispatch A | 88 | 88 | ✓ |
| Yield Variance | -6% | -6% | ✓ |
| Oil Variance | +5% | +5% | ✓ |
| Invoice A Total | ₹7,875 | ₹7,875 | ✓ |
| Outstanding A | ₹3,875 | ₹3,875 | ✓ |
| Shortage B | 32 packets | 32 packets | ✓ |
| Cost/Packet | ₹31.14 | ₹31.14 | ✓ |

---

## Additional Demo Points (If Time Permits)

### Multi-Role Access Control
- Show Salesman cannot see other salesman's orders
- Show Accountant read-only access
- Show Owner dashboard with all metrics

### Stock Ledger Traceability
- Click any stock balance → view full movement history
- Each movement links to source document
- Reversal workflow demonstration

### GST Reports
- GSTR-1 structured data preview
- GSTR-3B summary with ITC calculation

### API Documentation
- Show Swagger UI at `/api/docs/`
- Demonstrate API-first design

---

## Troubleshooting Tips for Live Demo

| Issue | Solution |
|-------|----------|
| Docker not starting | `docker-compose down -v && docker-compose up -d` |
| Migration errors | `docker-compose exec backend python manage.py migrate --fake-initial` |
| Seed data issues | Check logs: `docker-compose logs backend` |
| Frontend not loading | Check `NEXT_PUBLIC_API_URL` in `.env` |
| Stock not updating | Verify movements are posted (`is_posted=True`) |

---

## Post-Demo Q&A Preparation

**Common Questions**:
1. *How do you handle partial dispatch?* - Dispatch item qty < invoice item qty, order stays PARTIALLY_DISPATCHED
2. *Can BOM be changed after production?* - Versioned BOMs preserve historical accuracy
3. *What if GST rates change?* - GSTRate model with effective dates, auto-resolved by invoice date
4. *How is WAC calculated with returns?* - Returns use original issue cost, WAC recalculated on receipt
5. *Can this scale to multiple warehouses?* - StockLocation model supports multi-warehouse, transfers implemented
6. *Is there offline support for salesmen?* - PWA-ready, IndexedDB sync queue designed (not fully implemented)
7. *How do you handle damaged goods returns?* - SalesReturn creates positive stock movement, credit note workflow

---

*End of Demo Script*