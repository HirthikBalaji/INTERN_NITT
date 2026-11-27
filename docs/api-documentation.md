# Order-to-Audit ERP System - API Documentation

## Base URL
- Development: `http://localhost:8000/api/`
- Production: `https://api.yourdomain.com/api/`

## Authentication

All API endpoints require authentication via Token Authentication.

### Login
```http
POST /api/auth/auth/login/
Content-Type: application/json

{
  "email": "admin@nit-snacks.com",
  "password": "demo123"
}
```

Response:
```json
{
  "token": "abc123...",
  "user": {
    "id": 1,
    "username": "admin",
    "email": "admin@nit-snacks.com",
    "first_name": "Factory",
    "last_name": "Admin",
    "role": "FACTORY_ADMIN",
    "role_display": "Factory Admin"
  }
}
```

### Logout
```http
POST /api/auth/auth/logout/
Authorization: Token abc123...
```

### Get Current User
```http
GET /api/auth/auth/me/
Authorization: Token abc123...
```

### Change Password
```http
POST /api/auth/auth/change-password/
Authorization: Token abc123...
Content-Type: application/json

{
  "old_password": "demo123",
  "new_password": "newpassword123",
  "new_password_confirm": "newpassword123"
}
```

## Pagination

All list endpoints support pagination:
- `page` - Page number (default: 1)
- `page_size` - Items per page (default: 20, max: 100)

Response format:
```json
{
  "count": 100,
  "next": "http://localhost:8000/api/masters/products/?page=2",
  "previous": null,
  "results": [...]
}
```

## Filtering

Use query parameters for filtering:
- `search` - Search across relevant fields
- `ordering` - Order by field (prefix with `-` for descending)
- Field-specific filters vary by endpoint

Example:
```
GET /api/masters/products/?search=murukku&category=1&ordering=-created_at
```

## Error Responses

Standard error format:
```json
{
  "detail": "Error message",
  "code": "error_code"
}
```

Validation errors:
```json
{
  "field_name": ["Error message 1", "Error message 2"],
  "non_field_errors": ["General error"]
}
```

HTTP Status Codes:
- 200 - Success
- 201 - Created
- 400 - Bad Request / Validation Error
- 401 - Unauthorized
- 403 - Forbidden
- 404 - Not Found
- 500 - Server Error

---

## Masters API

### Units of Measurement

#### List Units
```http
GET /api/masters/units/
```

#### Create Unit
```http
POST /api/masters/units/
{
  "code": "kg",
  "name": "Kilogram",
  "category": "WEIGHT",
  "is_base": true,
  "conversion_factor": "1"
}
```

### Product Categories

#### List Categories
```http
GET /api/masters/categories/
```

### Products

#### List Products
```http
GET /api/masters/products/
```

#### Create Product
```http
POST /api/masters/products/
{
  "code": "MRK",
  "name": "Murukku",
  "category": 1,
  "description": "Traditional South Indian snack",
  "hsn_code": "190590",
  "gst_rate": "5.00",
  "unit": 1
}
```

### Product Variants

#### List Variants
```http
GET /api/masters/variants/
```

#### Create Variant
```http
POST /api/masters/variants/
{
  "product": 1,
  "code": "MRK-200",
  "name": "Murukku 200g",
  "weight": "200",
  "unit": 3,
  "packets_per_carton": 20
}
```

### Customers

#### List Customers
```http
GET /api/masters/customers/
```

#### Create Customer
```http
POST /api/masters/customers/
{
  "code": "RET-A",
  "name": "Retailer A",
  "gstin": "33ABCDE1234F1Z5",
  "pan": "ABCDE1234F",
  "address": "123 Main Street, T Nagar",
  "city": "Chennai",
  "state": "Tamil Nadu",
  "pincode": "600017",
  "phone": "9876543210",
  "email": "retailer.a@example.com",
  "credit_limit": "50000",
  "payment_terms_days": 30
}
```

### Suppliers

#### List Suppliers
```http
GET /api/masters/suppliers/
```

### Raw Materials

#### List Raw Materials
```http
GET /api/masters/raw-materials/
```

### Packaging Materials

#### List Packaging Materials
```http
GET /api/masters/packaging-materials/
```

### Price Lists

#### List Price Lists
```http
GET /api/masters/price-lists/
```

#### Set Default Price List
```http
POST /api/masters/price-lists/{id}/set_default/
```

### Product Prices

#### List Prices
```http
GET /api/masters/prices/
```

---

## Inventory API

### Stock Locations

#### List Locations
```http
GET /api/inventory/locations/
```

### Batches

#### List Batches
```http
GET /api/inventory/batches/
```

### Inventory Items (Current Stock)

#### List Stock Items
```http
GET /api/inventory/items/
```

#### Stock Summary
```http
GET /api/inventory/items/summary/?item_type=RAW_MATERIAL&location=1
```

#### Low Stock Items
```http
GET /api/inventory/items/low_stock/
```

### Stock Movements (Ledger)

#### List Movements
```http
GET /api/inventory/movements/
```

#### Get Stock Ledger
```http
GET /api/inventory/movements/ledger/?item_type=RAW_MATERIAL&location=1&raw_material=1&from_date=2024-01-01&to_date=2024-01-31
```

#### Get Stock Balance
```http
GET /api/inventory/movements/balance/?item_type=RAW_MATERIAL&location=1&raw_material=1
```

#### Post Movement
```http
POST /api/inventory/movements/
{
  "date": "2024-01-15T10:00:00Z",
  "movement_type": "PURCHASE_RECEIPT",
  "source_document_type": "PURCHASE_RECEIPT",
  "source_document_id": 1,
  "source_document_ref": "PR-000001",
  "item_type": "RAW_MATERIAL",
  "raw_material": 1,
  "quantity": "100",
  "unit": 1,
  "unit_cost": "42.00",
  "location": 1,
  "remarks": "Opening stock"
}
```

#### Post a Draft Movement
```http
POST /api/inventory/movements/{id}/post/
```

#### Reverse a Movement
```http
POST /api/inventory/movements/{id}/reverse/
{
  "reason": "Data entry error"
}
```

### Stock Adjustments

#### List Adjustments
```http
GET /api/inventory/adjustments/
```

#### Create Adjustment
```http
POST /api/inventory/adjustments/
{
  "date": "2024-01-15",
  "reason": "PHYSICAL_COUNT",
  "reason_description": "Physical count variance",
  "lines": [
    {
      "item_type": "RAW_MATERIAL",
      "raw_material": 1,
      "location": 1,
      "quantity": "-5",
      "unit": 1,
      "unit_cost": "42.00",
      "remarks": "Physical count shortage"
    }
  ]
}
```

#### Post Adjustment
```http
POST /api/inventory/adjustments/{id}/post/
```

---

## Production API

### Bill of Materials

#### List BOMs
```http
GET /api/production/boms/
```

#### Create BOM
```http
POST /api/production/boms/
{
  "product_variant": 1,
  "version": 1,
  "batch_size": "200",
  "batch_unit": 3,
  "effective_from": "2024-01-01",
  "yield_percent": "100",
  "tolerance_percent": "3",
  "items": [
    {
      "item_type": "RAW_MATERIAL",
      "raw_material": 1,
      "quantity": "40",
      "unit": 1
    },
    {
      "item_type": "PACKAGING_MATERIAL",
      "packaging_material": 1,
      "quantity": "200",
      "unit": 3
    }
  ]
}
```

#### Get BOM Requirements
```http
GET /api/production/boms/{id}/requirements/?quantity=200
```

#### Check Material Availability
```http
GET /api/production/boms/{id}/check_availability/?quantity=200&location=1
```

### Production Runs

#### List Runs
```http
GET /api/production/runs/
```

#### Create Production Run
```http
POST /api/production/runs/
{
  "product_variant": 1,
  "bom": 1,
  "planned_quantity": "200",
  "planned_date": "2024-01-15",
  "supervisor": 2,
  "labour_cost": "1200",
  "power_gas_cost": "600"
}
```

#### Start Run
```http
POST /api/production/runs/{id}/start/
```

#### Issue Materials
```http
POST /api/production/runs/{id}/issue_materials/
{
  "location": 1,
  "items": [
    {
      "material_issue_id": 1,
      "actual_quantity": "40"
    },
    {
      "material_issue_id": 2,
      "actual_quantity": "10.5"
    }
  ]
}
```

#### Record Output
```http
POST /api/production/runs/{id}/record_output/
{
  "location": 1,
  "good_quantity": "188",
  "damaged_packaging_quantity": "6",
  "waste_quantity": "0",
  "cartons_used": 9,
  "notes": "Good run"
}
```

#### Calculate Cost
```http
POST /api/production/runs/{id}/calculate_cost/
```

#### Get Variance Report
```http
GET /api/production/runs/{id}/variance_report/
```

### Production Waste

#### List Waste Records
```http
GET /api/production/waste/
```

---

## Sales API

### Sales Orders

#### List Orders
```http
GET /api/sales/orders/
```

#### Create Order (Salesman)
```http
POST /api/sales/orders/
{
  "customer": 1,
  "price_list": 1,
  "order_date": "2024-01-15",
  "required_date": "2024-01-20",
  "items": [
    {
      "product_variant": 1,
      "quantity": "150",
      "discount_percent": "0"
    }
  ]
}
```

#### Submit Order
```http
POST /api/sales/orders/{id}/submit/
```

#### Approve Order (Admin)
```http
POST /api/sales/orders/{id}/approve/
```

#### Reject Order (Admin)
```http
POST /api/sales/orders/{id}/reject/
{
  "reason": "Insufficient stock"
}
```

#### Generate Invoice (Admin)
```http
POST /api/sales/orders/{id}/generate_invoice/
```

#### My Orders (Salesman)
```http
GET /api/sales/orders/my_orders/
```

#### Pending Approval (Admin)
```http
GET /api/sales/orders/pending_approval/
```

### Invoices

#### List Invoices
```http
GET /api/sales/invoices/
```

#### Post Invoice
```http
POST /api/sales/invoices/{id}/post/
```

#### Cancel Invoice
```http
POST /api/sales/invoices/{id}/cancel/
{
  "reason": "Customer cancelled order"
}
```

### Dispatches

#### List Dispatches
```http
GET /api/sales/dispatches/
```

#### Create Dispatch
```http
POST /api/sales/dispatches/create_dispatch/
{
  "invoice": 1,
  "items": [
    {
      "invoice_item": 1,
      "quantity": "150"
    }
  ],
  "location": 1,
  "transporter_name": "ABC Transport",
  "vehicle_number": "TN-01-AB-1234",
  "lr_number": "LR-001"
}
```

### Sales Returns

#### Process Return
```http
POST /api/sales/returns/process_return/
{
  "invoice": 1,
  "customer": 1,
  "reason": "Damaged goods",
  "items": [
    {
      "invoice_item": 1,
      "quantity": "10"
    }
  ]
}
```

---

## Purchases API

### Purchase Orders

#### List POs
```http
GET /api/purchases/orders/
```

#### Create PO
```http
POST /api/purchases/orders/
{
  "supplier": 1,
  "order_date": "2024-01-15",
  "expected_date": "2024-01-20",
  "items": [
    {
      "item_type": "RAW_MATERIAL",
      "raw_material": 1,
      "quantity": "60",
      "unit": 1,
      "unit_price": "45.00",
      "gst_rate": "5.00"
    }
  ]
}
```

#### Approve PO
```http
POST /api/purchases/orders/{id}/approve/
```

### Purchase Receipts

#### List Receipts
```http
GET /api/purchases/receipts/
```

#### Create Receipt
```http
POST /api/purchases/receipts/
{
  "purchase_order": 1,
  "receipt_date": "2024-01-15",
  "supplier_invoice_number": "SUP-INV-001",
  "items": [
    {
      "purchase_order_item": 1,
      "quantity": "60"
    }
  ]
}
```

#### Post Receipt (Updates Inventory)
```http
POST /api/purchases/receipts/{id}/post/
{
  "location": 1
}
```

---

## GST API

### GST Rates

#### List Rates
```http
GET /api/gst/rates/
```

### GSTR-1 Report
```http
GET /api/gst/reports/gstr1/?financial_year=2024-25&period=2024-01
```

### GSTR-3B Report
```http
GET /api/gst/reports/gstr3b/?financial_year=2024-25&period=2024-01
```

### Outward Summary
```http
GET /api/gst/reports/outward_summary/?financial_year=2024-25
```

### Inward Summary
```http
GET /api/gst/reports/inward_summary/?financial_year=2024-25&period=2024-01
```

---

## Payments API

### Payments

#### List Payments
```http
GET /api/payments/payments/
```

#### Create Payment
```http
POST /api/payments/payments/
{
  "customer": 1,
  "payment_date": "2024-01-20",
  "payment_mode": "BANK_TRANSFER",
  "amount": "4000",
  "reference_number": "TXN-001"
}
```

#### Post Payment
```http
POST /api/payments/payments/{id}/post/
```

#### Allocate Payment
```http
POST /api/payments/payments/{id}/allocate/
[
  {
    "invoice": 1,
    "amount": "4000"
  }
]
```

#### Auto-Allocate (FIFO)
```http
POST /api/payments/payments/{id}/auto_allocate/
```

### Receivables

#### List Receivables
```http
GET /api/payments/receivables/
```

#### Ageing Report
```http
GET /api/payments/receivables/ageing_report/
```

### Expenses

#### List Expenses
```http
GET /api/payments/expenses/
```

#### Create Expense
```http
POST /api/payments/expenses/
{
  "category": "LABOUR",
  "date": "2024-01-15",
  "amount": "1200",
  "description": "Production labour",
  "production_run": 1
}
```

#### Allocate Cost
```http
POST /api/payments/expenses/{id}/allocate_cost/
{
  "production_run": 1,
  "expense": 1,
  "amount": "1200"
}
```

---

## Costing API

### Product Costings

#### List Costings
```http
GET /api/costing/products/
```

#### Update Selling Price
```http
PATCH /api/costing/products/{id}/
{
  "selling_price": "50.00"
}
```

#### Recalculate from Latest Run
```http
POST /api/costing/products/{id}/recalculate/
```

#### Cost Comparison (BOM vs Actual)
```http
GET /api/costing/products/{id}/comparison/
```

#### All Products Summary
```http
GET /api/costing/products/summary/
```

### Production Run Costings

#### List Run Costings
```http
GET /api/costing/runs/
```

#### Calculate Run Costing
```http
POST /api/costing/runs/calculate/
{
  "production_run": 1
}
```

---

## Reports API

### Generate Report
```http
POST /api/reports/generate/generate/
{
  "report_type": "SALES_REGISTER",
  "from_date": "2024-01-01",
  "to_date": "2024-01-31",
  "customer": 1,
  "export_format": "EXCEL"
}
```

### Available Report Types
```http
GET /api/reports/generate/types/
```

Report Types:
- `SALES_REGISTER` - Sales register with GST details
- `CUSTOMER_SALES` - Customer-wise sales summary
- `PRODUCT_SALES` - Product-wise sales summary
- `GST_OUTWARD` - GST outward supplies summary
- `PURCHASE_REGISTER` - Purchase register
- `RAW_MATERIAL_STOCK` - Raw material stock summary
- `PACKAGING_STOCK` - Packaging stock summary
- `FINISHED_GOODS_STOCK` - Finished goods stock summary
- `STOCK_LEDGER` - Detailed stock ledger
- `PRODUCTION_REGISTER` - Production register
- `CONSUMPTION_VARIANCE` - Planned vs actual consumption
- `YIELD_VARIANCE` - Yield variance report
- `WASTAGE_REPORT` - Wastage report
- `PRODUCT_COSTING` - Product costing report
- `PAYMENTS_COLLECTIONS` - Payments and collections
- `CUSTOMER_OUTSTANDING` - Customer outstanding
- `RECEIVABLE_AGEING` - Receivable ageing

### Export Formats
- `JSON` - Default
- `CSV` - Comma-separated values
- `EXCEL` - Excel workbook
- `PDF` - PDF document (not yet implemented)

---

## Audit API

### Audit Logs

#### List Logs
```http
GET /api/audit/logs/
```

#### Advanced Filter
```http
POST /api/audit/logs/filter_logs/
{
  "action": "APPROVE",
  "entity_type": "SALES_ORDER",
  "from_date": "2024-01-01T00:00:00Z",
  "to_date": "2024-01-31T23:59:59Z",
  "limit": 100
}
```

#### Entity History
```http
GET /api/audit/logs/entity_history/?entity_type=SALES_ORDER&entity_id=1
```

#### My Activity
```http
GET /api/audit/logs/my_activity/?from_date=2024-01-01
```

### Business Events

#### Event Timeline
```http
GET /api/audit/events/timeline/?from_date=2024-01-01&severities=WARNING,CRITICAL
```

#### Dashboard Summary
```http
GET /api/audit/events/dashboard/
```

### Document Revisions

#### Document History
```http
GET /api/audit/revisions/document_history/?document_type=BOM&document_id=1
```

---

## OpenAPI/Swagger Documentation

Interactive API documentation available at:
- Swagger UI: `http://localhost:8000/api/docs/`
- ReDoc: `http://localhost:8000/api/redoc/`
- OpenAPI Schema: `http://localhost:8000/api/schema/`

---

## Rate Limiting

- Auth endpoints: 10 requests/minute
- API endpoints: 1000 requests/minute

---

## Webhooks (Future)

Webhook endpoints for external integrations will be added in future versions.