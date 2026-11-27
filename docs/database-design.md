# Order-to-Audit ERP System - Database Design

## Overview

This document describes the PostgreSQL database schema for the Order-to-Audit ERP System. The design follows relational best practices with emphasis on financial correctness, traceability, and manufacturing domain requirements.

## Design Principles

1. **Financial Precision**: All monetary values use `NUMERIC`/`DECIMAL` types
2. **Traceability**: Every stock/financial change has a source document
3. **Immutability**: Posted transactions cannot be modified, only reversed
4. **Normalization**: 3NF with strategic denormalization for performance
5. **Constraints**: Database-level enforcement of business rules

## Entity Relationship Diagram

```
┌─────────────────┐       ┌──────────────────┐       ┌─────────────────┐
│   accounts_user │       │  masters_customer│       │ masters_product │
├─────────────────┤       ├──────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)          │       │ id (PK)         │
│ username        │       │ code (UK)        │       │ code (UK)       │
│ email (UK)      │       │ name             │       │ name            │
│ role            │◄──────│ state            │       │ category_id (FK)│
│ ...             │       │ gstin            │       │ unit_id (FK)    │
└────────┬────────┘       │ credit_limit     │       │ hsn_code        │
         │                │ payment_terms    │       │ gst_rate        │
         │                └────────┬─────────┘       └────────┬────────┘
         │                         │                          │
         │                         │                          ▼
         │                ┌──────────────────┐       ┌─────────────────┐
         │                │sales_salesorder  │       │masters_productvariant│
         │                ├──────────────────┤       ├─────────────────┤
         │                │ id (PK)          │       │ id (PK)         │
         │                │ order_number(UK) │       │ product_id (FK) │
         │                │ customer_id (FK) │       │ code (UK)       │
         │                │ salesman_id (FK) │       │ name            │
         │                │ price_list_id(FK)│       │ weight          │
         │                │ status           │       │ unit_id (FK)    │
         │                │ subtotal         │       │ packets_per_ctn │
         │                │ tax_amount       │       └────────┬────────┘
         │                │ total_amount     │                │
         │                └────────┬─────────┘                │
         │                         │                          │
         ▼                         ▼                          ▼
┌─────────────────┐       ┌──────────────────┐       ┌─────────────────┐
│accounts_salesman│       │ sales_orderitem  │       │production_billof│
│customerassignmnt│       ├──────────────────┤       │materials        │
├─────────────────┤       │ id (PK)          │       ├─────────────────┤
│ id (PK)         │       │ order_id (FK)    │       │ id (PK)         │
│ salesman_id(FK) │       │ product_variant  │       │ product_var_id  │
│ customer_id(FK) │       │     _id (FK)     │       │     (FK)        │
│ is_active       │       │ quantity         │       │ version         │
└─────────────────┘       │ unit_price       │       │ batch_size      │
                          │ discount_percent │       │ batch_unit_id   │
                          │ gst_rate         │       │     (FK)        │
                          └──────────────────┘       │ effective_from  │
                                                     │ yield_percent   │
                                                     │ tolerance_pct   │
                                                     └────────┬────────┘
                                                              │
                                              ┌───────────────┼───────────────┐
                                              ▼               ▼               ▼
                                      ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
                                      │production_  │ │production_  │ │production_  │
                                      │bomitem      │ │productionrun│ │materialissue│
                                      ├─────────────┤ ├─────────────┤ ├─────────────┤
                                      │ id (PK)     │ │ id (PK)     │ │ id (PK)     │
                                      │ bom_id(FK)  │ │ run_number  │ │ run_id(FK)  │
                                      │ item_type   │ │ (UK)        │ │ bom_item_id │
                                      │ raw_mat_id  │ │ product_var │ │ (FK)        │
                                      │  (FK)       │ │  _id (FK)   │ │ std_qty     │
                                      │ pkg_mat_id  │ │ bom_id(FK)  │ │ actual_qty  │
                                      │  (FK)       │ │ planned_qty │ │ variance_%  │
                                      │ quantity    │ │ good_output │ │ unit_cost   │
                                      │ unit_id(FK) │ │ status      │ └─────────────┘
                                      └─────────────┘ └──────┬──────┘
                                                             │
                                     ┌───────────────────────┼───────────────────────┐
                                     ▼                       ▼                       ▼
                             ┌─────────────┐         ┌─────────────┐         ┌─────────────┐
                             │production_  │         │production_  │ │production_  │
                             │output       │         │waste        │ │costing_run  │
                             ├─────────────┤         ├─────────────┤ │costing      │
                             │ id (PK)     │         │ id (PK)     │ ├─────────────┤
                             │ run_id(FK)  │         │ run_id(FK)  │ │ run_id(FK)  │
                             │ good_qty    │         │ waste_type  │ │ material_   │
                             │ dmg_pkg_qty │         │ quantity    │ │ cost        │
                             │ waste_qty   │         │ total_cost  │ │ labour_cost │
                             │ cartons_used│         └─────────────┘ │ power_cost  │
                             └─────────────┘                       │ total_cost  │
                                                                   │ cost_per_pkt│
                                                                   └─────────────┘


┌─────────────────┐       ┌──────────────────┐       ┌─────────────────┐
│masters_rawmat   │       │inventory_        │       │inventory_       │
├─────────────────┤       │stocklocation     │       │inventoryitem    │
│ id (PK)         │       ├──────────────────┤       ├─────────────────┤
│ code (UK)       │       │ id (PK)          │       │ id (PK)         │
│ name            │       │ code (UK)        │       │ item_type       │
│ unit_id (FK)    │       │ name             │       │ raw_mat_id(FK)  │
│ current_avg_cost│       │ is_active        │       │ pkg_mat_id(FK)  │
│ reorder_level   │       └────────┬─────────┘       │ prod_var_id(FK) │
└────────┬────────┘                │               │ location_id(FK) │
         │                         │               │ batch_id (FK)   │
         │                         │               │ current_qty     │
         ▼                         ▼               │ current_value   │
┌─────────────────┐       ┌──────────────────┐    │ avg_cost        │
│masters_packaging│       │inventory_        │    └────────┬────────┘
│material         │       │stockmovement     │             │
├─────────────────┤       ├──────────────────┤             │
│ id (PK)         │       │ id (PK)          │             │
│ code (UK)       │       │ movement_number  │             ▼
│ name            │       │ (UK)             │      ┌──────────────────┐
│ unit_id (FK)    │       │ date             │      │inventory_batch   │
│ current_avg_cost│       │ movement_type    │      ├──────────────────┤
│ reorder_level   │       │ source_doc_type  │      │ id (PK)          │
└────────┬────────┘       │ source_doc_id    │      │ batch_number(UK) │
         │                │ item_type        │      │ item_type        │
         │                │ raw_mat_id (FK)  │      │ raw_mat_id (FK)  │
         │                │ pkg_mat_id (FK)  │      │ pkg_mat_id (FK)  │
         │                │ prod_var_id (FK) │      │ prod_var_id (FK) │
         ▼                │ quantity         │      │ quantity         │
┌─────────────────┐       │ unit_id (FK)     │      │ unit_id (FK)     │
│inventory_       │       │ unit_cost        │      │ unit_cost        │
│stockadjustment  │       │ total_value      │      │ expiry_date      │
├─────────────────┤       │ location_id(FK)  │      │ supplier_id(FK)  │
│ id (PK)         │       │ to_location_id   │      │ purchase_rcpt_id │
│ adj_number(UK)  │       │ batch_id (FK)    │      │ production_run_id│
│ date            │       │ created_by_id(FK)│      └──────────────────┘
│ reason          │       │ is_posted        │
│ created_by_id   │       │ posted_at        │
│ is_posted       │       └────────┬─────────┘
└────────┬────────┘                │
         │                         │
         ▼                         ▼
┌─────────────────┐       ┌──────────────────┐
│inventory_       │       │inventory_        │
│stockadjustment  │       │stockmovement     │
│line             │       │(reversal for     │
├─────────────────┤       │ adjustment)      │
│ id (PK)         │       └──────────────────┘
│ adjustment_id(FK) 
│ item_type       │
│ raw_mat_id(FK)  │
│ pkg_mat_id(FK)  │
│ prod_var_id(FK) │
│ batch_id (FK)   │
│ location_id(FK) │
│ quantity        │
│ unit_id (FK)    │
│ unit_cost       │
└─────────────────┘
```

## Core Tables Detail

### 1. Authentication & Authorization

#### accounts_user
```sql
CREATE TABLE accounts_user (
    id BIGSERIAL PRIMARY KEY,
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMPTZ,
    is_superuser BOOLEAN DEFAULT FALSE,
    username VARCHAR(150) UNIQUE NOT NULL,
    first_name VARCHAR(150) DEFAULT '',
    last_name VARCHAR(150) DEFAULT '',
    email VARCHAR(254) UNIQUE NOT NULL,
    is_staff BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    date_joined TIMESTAMPTZ DEFAULT NOW(),
    phone VARCHAR(15) DEFAULT '',
    role VARCHAR(30) NOT NULL CHECK (role IN (
        'SALESMAN', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR', 
        'ACCOUNTANT', 'OWNER'
    ))
);
```

#### accounts_salesman_customer_assignment
```sql
CREATE TABLE accounts_salesman_customer_assignment (
    id BIGSERIAL PRIMARY KEY,
    salesman_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE CASCADE,
    customer_id BIGINT NOT NULL REFERENCES masters_customer(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ DEFAULT NOW(),
    assigned_by_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE(salesman_id, customer_id)
);
```

### 2. Master Data

#### masters_unit_of_measurement
```sql
CREATE TABLE masters_unit_of_measurement (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(10) UNIQUE NOT NULL,
    name VARCHAR(50) NOT NULL,
    base_unit_id BIGINT REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    conversion_factor NUMERIC(20,10) DEFAULT 1,
    is_base BOOLEAN DEFAULT FALSE,
    category VARCHAR(20) NOT NULL CHECK (category IN (
        'WEIGHT', 'VOLUME', 'COUNT', 'PACKAGING'
    )),
    description TEXT DEFAULT ''
);
```

#### masters_product_category
```sql
CREATE TABLE masters_product_category (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT DEFAULT '',
    is_active BOOLEAN DEFAULT TRUE
);
```

#### masters_product
```sql
CREATE TABLE masters_product (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    category_id BIGINT NOT NULL REFERENCES masters_product_category(id) ON DELETE PROTECT,
    description TEXT DEFAULT '',
    hsn_code VARCHAR(20) DEFAULT '',
    gst_rate NUMERIC(5,2) DEFAULT 5.00,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### masters_product_variant
```sql
CREATE TABLE masters_product_variant (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES masters_product(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(200) NOT NULL,
    weight NUMERIC(10,3) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    packets_per_carton INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE(product_id, code)
);
```

#### masters_customer
```sql
CREATE TABLE masters_customer (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    gstin VARCHAR(15) DEFAULT '',
    pan VARCHAR(10) DEFAULT '',
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    pincode VARCHAR(6) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(254) DEFAULT '',
    credit_limit NUMERIC(12,2) DEFAULT 0,
    payment_terms_days INTEGER DEFAULT 30,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### masters_supplier
```sql
CREATE TABLE masters_supplier (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    gstin VARCHAR(15) DEFAULT '',
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    pincode VARCHAR(6) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(254) DEFAULT '',
    contact_person VARCHAR(100) DEFAULT '',
    payment_terms_days INTEGER DEFAULT 30,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### masters_raw_material
```sql
CREATE TABLE masters_raw_material (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    current_avg_cost NUMERIC(12,4) DEFAULT 0,
    reorder_level NUMERIC(12,4) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### masters_packaging_material
```sql
CREATE TABLE masters_packaging_material (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    current_avg_cost NUMERIC(12,4) DEFAULT 0,
    reorder_level NUMERIC(12,4) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### masters_price_list
```sql
CREATE TABLE masters_price_list (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT DEFAULT '',
    is_default BOOLEAN DEFAULT FALSE,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active BOOLEAN DEFAULT TRUE
);
```

#### masters_product_price
```sql
CREATE TABLE masters_product_price (
    id BIGSERIAL PRIMARY KEY,
    price_list_id BIGINT NOT NULL REFERENCES masters_price_list(id) ON DELETE CASCADE,
    product_variant_id BIGINT NOT NULL REFERENCES masters_product_variant(id) ON DELETE CASCADE,
    price NUMERIC(12,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'INR',
    UNIQUE(price_list_id, product_variant_id)
);
```

### 3. Inventory (Core Engine)

#### inventory_stock_location
```sql
CREATE TABLE inventory_stock_location (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT DEFAULT '',
    is_active BOOLEAN DEFAULT TRUE
);
```

#### inventory_inventory_item (Materialized Balances)
```sql
CREATE TABLE inventory_inventory_item (
    id BIGSERIAL PRIMARY KEY,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL', 'FINISHED_GOOD', 'WIP'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    product_variant_id BIGINT REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    location_id BIGINT NOT NULL REFERENCES inventory_stock_location(id) ON DELETE PROTECT,
    batch_id BIGINT REFERENCES inventory_batch(id) ON DELETE PROTECT,
    current_quantity NUMERIC(20,4) DEFAULT 0,
    current_value NUMERIC(20,4) DEFAULT 0,
    avg_cost NUMERIC(20,4) DEFAULT 0,
    last_movement_date TIMESTAMPTZ,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT inventory_item_type_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL) OR
        (item_type IN ('FINISHED_GOOD', 'WIP') AND product_variant_id IS NOT NULL)
    )
);

CREATE INDEX idx_inv_item_type_loc ON inventory_inventory_item(item_type, location_id);
CREATE INDEX idx_inv_item_raw_loc ON inventory_inventory_item(raw_material_id, location_id);
CREATE INDEX idx_inv_item_pkg_loc ON inventory_inventory_item(packaging_material_id, location_id);
CREATE INDEX idx_inv_item_fg_loc ON inventory_inventory_item(product_variant_id, location_id);
```

#### inventory_stock_movement (Immutable Ledger)
```sql
CREATE TABLE inventory_stock_movement (
    id BIGSERIAL PRIMARY KEY,
    movement_number VARCHAR(50) UNIQUE NOT NULL,
    date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    movement_type VARCHAR(30) NOT NULL CHECK (movement_type IN (
        'PURCHASE_RECEIPT', 'PRODUCTION_OUTPUT', 'SALES_RETURN',
        'POSITIVE_ADJUSTMENT', 'STOCK_TRANSFER_IN',
        'PRODUCTION_ISSUE', 'SALES_DISPATCH', 'NEGATIVE_ADJUSTMENT',
        'STOCK_TRANSFER_OUT', 'WASTAGE', 'PRODUCTION_DAMAGED_PACKAGING'
    )),
    source_document_type VARCHAR(30) NOT NULL CHECK (source_document_type IN (
        'PURCHASE_RECEIPT', 'PURCHASE_ORDER', 'PRODUCTION_RUN',
        'SALES_ORDER', 'INVOICE', 'DISPATCH', 'SALES_RETURN',
        'STOCK_ADJUSTMENT', 'STOCK_TRANSFER', 'MANUAL'
    )),
    source_document_id BIGINT NOT NULL,
    source_document_ref VARCHAR(100) DEFAULT '',
    
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL', 'FINISHED_GOOD', 'WIP'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    product_variant_id BIGINT REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    
    quantity NUMERIC(20,4) NOT NULL,  -- Positive for receipt, negative for issue
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) DEFAULT 0,
    total_value NUMERIC(20,4) DEFAULT 0,
    
    batch_id BIGINT REFERENCES inventory_batch(id) ON DELETE PROTECT,
    location_id BIGINT NOT NULL REFERENCES inventory_stock_location(id) ON DELETE PROTECT,
    to_location_id BIGINT REFERENCES inventory_stock_location(id) ON DELETE PROTECT,
    
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    
    remarks TEXT DEFAULT '',
    is_posted BOOLEAN DEFAULT FALSE,
    posted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT stock_movement_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL) OR
        (item_type IN ('FINISHED_GOOD', 'WIP') AND product_variant_id IS NOT NULL)
    ),
    CONSTRAINT stock_movement_qty_not_zero CHECK (quantity != 0)
);

CREATE INDEX idx_stock_mov_type_date ON inventory_stock_movement(movement_type, date);
CREATE INDEX idx_stock_mov_source ON inventory_stock_movement(source_document_type, source_document_id);
CREATE INDEX idx_stock_mov_raw_date ON inventory_stock_movement(item_type, raw_material_id, date);
CREATE INDEX idx_stock_mov_pkg_date ON inventory_stock_movement(item_type, packaging_material_id, date);
CREATE INDEX idx_stock_mov_fg_date ON inventory_stock_movement(item_type, product_variant_id, date);
CREATE INDEX idx_stock_mov_batch_date ON inventory_stock_movement(batch_id, date);
CREATE INDEX idx_stock_mov_loc_date ON inventory_stock_movement(location_id, date);
CREATE INDEX idx_stock_mov_posted_date ON inventory_stock_movement(is_posted, date);
```

#### inventory_batch
```sql
CREATE TABLE inventory_batch (
    id BIGSERIAL PRIMARY KEY,
    batch_number VARCHAR(50) UNIQUE NOT NULL,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL', 'FINISHED_GOOD', 'WIP'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    product_variant_id BIGINT REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    manufacture_date DATE,
    expiry_date DATE,
    supplier_id BIGINT REFERENCES masters_supplier(id) ON DELETE PROTECT,
    purchase_receipt_id BIGINT REFERENCES purchases_purchasereceipt(id) ON DELETE PROTECT,
    production_run_id BIGINT REFERENCES production_productionrun(id) ON DELETE PROTECT,
    quantity NUMERIC(20,4) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT batch_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL) OR
        (item_type IN ('FINISHED_GOOD', 'WIP') AND product_variant_id IS NOT NULL)
    )
);
```

#### inventory_stock_adjustment
```sql
CREATE TABLE inventory_stock_adjustment (
    id BIGSERIAL PRIMARY KEY,
    adjustment_number VARCHAR(50) UNIQUE NOT NULL,
    date DATE NOT NULL,
    reason VARCHAR(30) NOT NULL CHECK (reason IN (
        'PHYSICAL_COUNT', 'DAMAGE', 'THEFT', 'EXPIRY',
        'QUALITY_REJECTION', 'RECLASSIFICATION', 'OTHER'
    )),
    reason_description TEXT NOT NULL,
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    is_posted BOOLEAN DEFAULT FALSE,
    posted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### inventory_stock_adjustment_line
```sql
CREATE TABLE inventory_stock_adjustment_line (
    id BIGSERIAL PRIMARY KEY,
    adjustment_id BIGINT NOT NULL REFERENCES inventory_stock_adjustment(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL', 'FINISHED_GOOD', 'WIP'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    product_variant_id BIGINT REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    batch_id BIGINT REFERENCES inventory_batch(id) ON DELETE PROTECT,
    location_id BIGINT NOT NULL REFERENCES inventory_stock_location(id) ON DELETE PROTECT,
    quantity NUMERIC(20,4) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) NOT NULL,
    remarks TEXT DEFAULT '',
    
    CONSTRAINT adj_line_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL) OR
        (item_type IN ('FINISHED_GOOD', 'WIP') AND product_variant_id IS NOT NULL)
    )
);
```

### 4. Production

#### production_bill_of_materials
```sql
CREATE TABLE production_bill_of_materials (
    id BIGSERIAL PRIMARY KEY,
    product_variant_id BIGINT NOT NULL REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    version INTEGER NOT NULL DEFAULT 1,
    batch_size NUMERIC(12,2) DEFAULT 1,
    batch_unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active BOOLEAN DEFAULT TRUE,
    yield_percent NUMERIC(5,2) DEFAULT 100,
    tolerance_percent NUMERIC(5,2) DEFAULT 3,
    notes TEXT DEFAULT '',
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(product_variant_id, version)
);
```

#### production_bom_item
```sql
CREATE TABLE production_bom_item (
    id BIGSERIAL PRIMARY KEY,
    bom_id BIGINT NOT NULL REFERENCES production_bill_of_materials(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    quantity NUMERIC(20,4) NOT NULL CHECK (quantity > 0),
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    is_optional BOOLEAN DEFAULT FALSE,
    notes TEXT DEFAULT '',
    
    CONSTRAINT bom_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL)
    )
);
```

#### production_production_run
```sql
CREATE TABLE production_production_run (
    id BIGSERIAL PRIMARY KEY,
    run_number VARCHAR(50) UNIQUE NOT NULL,
    product_variant_id BIGINT NOT NULL REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    bom_id BIGINT NOT NULL REFERENCES production_bill_of_materials(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PLANNED' CHECK (status IN (
        'PLANNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'
    )),
    planned_quantity NUMERIC(12,2) NOT NULL CHECK (planned_quantity > 0),
    planned_date DATE NOT NULL,
    actual_start_date TIMESTAMPTZ,
    actual_end_date TIMESTAMPTZ,
    
    good_output_quantity NUMERIC(12,2) DEFAULT 0,
    damaged_packaging_quantity NUMERIC(12,2) DEFAULT 0,
    waste_quantity NUMERIC(12,2) DEFAULT 0,
    
    yield_variance_percent NUMERIC(8,2) DEFAULT 0,
    yield_variance_flagged BOOLEAN DEFAULT FALSE,
    
    labour_cost NUMERIC(12,2) DEFAULT 0,
    power_gas_cost NUMERIC(12,2) DEFAULT 0,
    other_overhead_cost NUMERIC(12,2) DEFAULT 0,
    total_production_cost NUMERIC(12,2) DEFAULT 0,
    cost_per_packet NUMERIC(12,4) DEFAULT 0,
    
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    supervisor_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_prod_run_status_date ON production_production_run(status, planned_date);
CREATE INDEX idx_prod_run_product_date ON production_production_run(product_variant_id, planned_date);
```

#### production_material_issue
```sql
CREATE TABLE production_material_issue (
    id BIGSERIAL PRIMARY KEY,
    production_run_id BIGINT NOT NULL REFERENCES production_production_run(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    bom_item_id BIGINT NOT NULL REFERENCES production_bom_item(id) ON DELETE PROTECT,
    standard_quantity NUMERIC(20,4) NOT NULL,
    actual_quantity NUMERIC(20,4) NOT NULL DEFAULT 0,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) NOT NULL,
    total_cost NUMERIC(20,4) GENERATED ALWAYS AS (actual_quantity * unit_cost) STORED,
    consumption_variance_percent NUMERIC(8,2) GENERATED ALWAYS AS (
        CASE WHEN standard_quantity > 0 
        THEN ((actual_quantity - standard_quantity) / standard_quantity) * 100 
        ELSE 0 END
    ) STORED,
    consumption_variance_flagged BOOLEAN GENERATED ALWAYS AS (
        ABS(
            CASE WHEN standard_quantity > 0 
            THEN ((actual_quantity - standard_quantity) / standard_quantity) * 100 
            ELSE 0 END
        ) > 3
    ) STORED,
    issued_at TIMESTAMPTZ DEFAULT NOW(),
    issued_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    batch_id BIGINT REFERENCES inventory_batch(id) ON DELETE PROTECT,
    
    CONSTRAINT mat_issue_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL)
    )
);
```

#### production_output
```sql
CREATE TABLE production_output (
    id BIGSERIAL PRIMARY KEY,
    production_run_id BIGINT UNIQUE NOT NULL REFERENCES production_production_run(id) ON DELETE CASCADE,
    good_quantity NUMERIC(12,2) NOT NULL,
    damaged_packaging_quantity NUMERIC(12,2) DEFAULT 0,
    waste_quantity NUMERIC(12,2) DEFAULT 0,
    cartons_used INTEGER DEFAULT 0,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    recorded_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    notes TEXT DEFAULT ''
);
```

#### production_waste
```sql
CREATE TABLE production_waste (
    id BIGSERIAL PRIMARY KEY,
    production_run_id BIGINT NOT NULL REFERENCES production_production_run(id) ON DELETE CASCADE,
    waste_type VARCHAR(20) NOT NULL CHECK (waste_type IN (
        'RAW_MATERIAL', 'PACKAGING', 'FINISHED_GOOD', 'PROCESS'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    product_variant_id BIGINT REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    quantity NUMERIC(20,4) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) NOT NULL,
    total_cost NUMERIC(20,4) GENERATED ALWAYS AS (quantity * unit_cost) STORED,
    reason TEXT NOT NULL,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    recorded_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    
    CONSTRAINT waste_ref CHECK (
        (waste_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (waste_type = 'PACKAGING' AND packaging_material_id IS NOT NULL) OR
        (waste_type = 'FINISHED_GOOD' AND product_variant_id IS NOT NULL) OR
        (waste_type = 'PROCESS')
    )
);
```

### 5. Sales

#### sales_sales_order
```sql
CREATE TABLE sales_sales_order (
    id BIGSERIAL PRIMARY KEY,
    order_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id BIGINT NOT NULL REFERENCES masters_customer(id) ON DELETE PROTECT,
    salesman_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    price_list_id BIGINT NOT NULL REFERENCES masters_price_list(id) ON DELETE PROTECT,
    status VARCHAR(30) NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED',
        'INVOICED', 'PARTIALLY_DISPATCHED', 'DISPATCHED', 'CANCELLED'
    )),
    order_date DATE NOT NULL DEFAULT CURRENT_DATE,
    required_date DATE,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    rejection_reason TEXT DEFAULT '',
    subtotal NUMERIC(12,2) DEFAULT 0,
    tax_amount NUMERIC(12,2) DEFAULT 0,
    total_amount NUMERIC(12,2) DEFAULT 0,
    notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_so_status_date ON sales_sales_order(status, order_date);
CREATE INDEX idx_so_customer_date ON sales_sales_order(customer_id, order_date);
CREATE INDEX idx_so_salesman_date ON sales_sales_order(salesman_id, order_date);
```

#### sales_sales_order_item
```sql
CREATE TABLE sales_sales_order_item (
    id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES sales_sales_order(id) ON DELETE CASCADE,
    product_variant_id BIGINT NOT NULL REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    quantity NUMERIC(12,2) NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12,2) NOT NULL,
    discount_percent NUMERIC(5,2) DEFAULT 0,
    gst_rate NUMERIC(5,2) DEFAULT 5.00
);
```

#### sales_sales_approval
```sql
CREATE TABLE sales_sales_approval (
    id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES sales_sales_order(id) ON DELETE CASCADE,
    action VARCHAR(10) NOT NULL CHECK (action IN ('APPROVE', 'REJECT', 'MODIFY')),
    performed_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    performed_at TIMESTAMPTZ DEFAULT NOW(),
    comments TEXT DEFAULT '',
    previous_status VARCHAR(30) NOT NULL CHECK (previous_status IN (
        'DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED',
        'INVOICED', 'PARTIALLY_DISPATCHED', 'DISPATCHED', 'CANCELLED'
    )),
    new_status VARCHAR(30) NOT NULL CHECK (new_status IN (
        'DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED',
        'INVOICED', 'PARTIALLY_DISPATCHED', 'DISPATCHED', 'CANCELLED'
    ))
);
```

#### sales_invoice
```sql
CREATE TABLE sales_invoice (
    id BIGSERIAL PRIMARY KEY,
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    invoice_type VARCHAR(20) NOT NULL DEFAULT 'TAX_INVOICE' CHECK (invoice_type IN (
        'TAX_INVOICE', 'BILL_OF_SUPPLY', 'EXPORT_INVOICE'
    )),
    financial_year VARCHAR(9) NOT NULL,
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    due_date DATE NOT NULL,
    
    sales_order_id BIGINT NOT NULL REFERENCES sales_sales_order(id) ON DELETE PROTECT,
    customer_id BIGINT NOT NULL REFERENCES masters_customer(id) ON DELETE PROTECT,
    
    seller_name VARCHAR(200) NOT NULL,
    seller_address TEXT NOT NULL,
    seller_gstin VARCHAR(15) NOT NULL,
    seller_state VARCHAR(100) NOT NULL,
    
    buyer_name VARCHAR(200) NOT NULL,
    buyer_address TEXT NOT NULL,
    buyer_gstin VARCHAR(15) DEFAULT '',
    buyer_state VARCHAR(100) NOT NULL,
    place_of_supply VARCHAR(100) NOT NULL,
    
    subtotal NUMERIC(12,2) DEFAULT 0,
    cgst_amount NUMERIC(12,2) DEFAULT 0,
    sgst_amount NUMERIC(12,2) DEFAULT 0,
    igst_amount NUMERIC(12,2) DEFAULT 0,
    total_tax NUMERIC(12,2) DEFAULT 0,
    total_amount NUMERIC(12,2) DEFAULT 0,
    amount_in_words TEXT DEFAULT '',
    
    status VARCHAR(20) NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'POSTED', 'CANCELLED'
    )),
    posted_at TIMESTAMPTZ,
    posted_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    cancelled_at TIMESTAMPTZ,
    cancelled_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    cancellation_reason TEXT DEFAULT '',
    
    notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_inv_number ON sales_invoice(invoice_number);
CREATE INDEX idx_inv_date_status ON sales_invoice(date, status);
CREATE INDEX idx_inv_customer_date ON sales_invoice(customer_id, date);
CREATE INDEX idx_inv_fy_status ON sales_invoice(financial_year, status);
```

#### sales_invoice_item
```sql
CREATE TABLE sales_invoice_item (
    id BIGSERIAL PRIMARY KEY,
    invoice_id BIGINT NOT NULL REFERENCES sales_invoice(id) ON DELETE CASCADE,
    sales_order_item_id BIGINT NOT NULL REFERENCES sales_sales_order_item(id) ON DELETE PROTECT,
    product_variant_id BIGINT NOT NULL REFERENCES masters_product_variant(id) ON DELETE PROTECT,
    quantity NUMERIC(12,2) NOT NULL,
    unit_price NUMERIC(12,2) NOT NULL,
    discount_percent NUMERIC(5,2) DEFAULT 0,
    gst_rate NUMERIC(5,2) DEFAULT 5.00,
    hsn_code VARCHAR(20) NOT NULL,
    
    discount_amount NUMERIC(12,2) DEFAULT 0,
    taxable_amount NUMERIC(12,2) DEFAULT 0,
    cgst_rate NUMERIC(5,2) DEFAULT 0,
    sgst_rate NUMERIC(5,2) DEFAULT 0,
    igst_rate NUMERIC(5,2) DEFAULT 0,
    cgst_amount NUMERIC(12,2) DEFAULT 0,
    sgst_amount NUMERIC(12,2) DEFAULT 0,
    igst_amount NUMERIC(12,2) DEFAULT 0,
    total_amount NUMERIC(12,2) DEFAULT 0
);
```

#### sales_dispatch
```sql
CREATE TABLE sales_dispatch (
    id BIGSERIAL PRIMARY KEY,
    dispatch_number VARCHAR(50) UNIQUE NOT NULL,
    invoice_id BIGINT NOT NULL REFERENCES sales_invoice(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'DISPATCHED', 'DELIVERED', 'RETURNED'
    )),
    dispatch_date DATE NOT NULL DEFAULT CURRENT_DATE,
    delivery_date DATE,
    transporter_name VARCHAR(200) DEFAULT '',
    vehicle_number VARCHAR(20) DEFAULT '',
    lr_number VARCHAR(50) DEFAULT '',
    dispatched_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    received_by VARCHAR(200) DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### sales_dispatch_item
```sql
CREATE TABLE sales_dispatch_item (
    id BIGSERIAL PRIMARY KEY,
    dispatch_id BIGINT NOT NULL REFERENCES sales_dispatch(id) ON DELETE CASCADE,
    invoice_item_id BIGINT NOT NULL REFERENCES sales_invoice_item(id) ON DELETE PROTECT,
    quantity NUMERIC(12,2) NOT NULL CHECK (quantity > 0)
);
```

#### sales_sales_return
```sql
CREATE TABLE sales_sales_return (
    id BIGSERIAL PRIMARY KEY,
    return_number VARCHAR(50) UNIQUE NOT NULL,
    invoice_id BIGINT NOT NULL REFERENCES sales_invoice(id) ON DELETE PROTECT,
    customer_id BIGINT NOT NULL REFERENCES masters_customer(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'APPROVED', 'REJECTED', 'RECEIVED'
    )),
    return_date DATE NOT NULL DEFAULT CURRENT_DATE,
    reason TEXT NOT NULL,
    total_amount NUMERIC(12,2) DEFAULT 0,
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### sales_sales_return_item
```sql
CREATE TABLE sales_sales_return_item (
    id BIGSERIAL PRIMARY KEY,
    return_order_id BIGINT NOT NULL REFERENCES sales_sales_return(id) ON DELETE CASCADE,
    invoice_item_id BIGINT NOT NULL REFERENCES sales_invoice_item(id) ON DELETE PROTECT,
    quantity NUMERIC(12,2) NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12,2) NOT NULL,
    gst_rate NUMERIC(5,2) NOT NULL,
    line_total NUMERIC(12,2) NOT NULL
);
```

### 6. Purchases

#### purchases_purchase_order
```sql
CREATE TABLE purchases_purchase_order (
    id BIGSERIAL PRIMARY KEY,
    order_number VARCHAR(50) UNIQUE NOT NULL,
    supplier_id BIGINT NOT NULL REFERENCES masters_supplier(id) ON DELETE PROTECT,
    status VARCHAR(30) NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'SENT', 'CONFIRMED', 'PARTIALLY_RECEIVED', 'RECEIVED', 'CANCELLED'
    )),
    order_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expected_date DATE,
    subtotal NUMERIC(12,2) DEFAULT 0,
    tax_amount NUMERIC(12,2) DEFAULT 0,
    total_amount NUMERIC(12,2) DEFAULT 0,
    notes TEXT DEFAULT '',
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### purchases_purchase_order_item
```sql
CREATE TABLE purchases_purchase_order_item (
    id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES purchases_purchase_order(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    quantity NUMERIC(12,4) NOT NULL CHECK (quantity > 0),
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_price NUMERIC(12,4) NOT NULL,
    gst_rate NUMERIC(5,2) DEFAULT 5.00,
    discount_percent NUMERIC(5,2) DEFAULT 0,
    
    CONSTRAINT po_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL)
    )
);
```

#### purchases_purchase_receipt
```sql
CREATE TABLE purchases_purchase_receipt (
    id BIGSERIAL PRIMARY KEY,
    receipt_number VARCHAR(50) UNIQUE NOT NULL,
    purchase_order_id BIGINT NOT NULL REFERENCES purchases_purchase_order(id) ON DELETE PROTECT,
    supplier_id BIGINT NOT NULL REFERENCES masters_supplier(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'POSTED', 'CANCELLED'
    )),
    receipt_date DATE NOT NULL DEFAULT CURRENT_DATE,
    supplier_invoice_number VARCHAR(100) DEFAULT '',
    supplier_invoice_date DATE,
    subtotal NUMERIC(12,2) DEFAULT 0,
    tax_amount NUMERIC(12,2) DEFAULT 0,
    total_amount NUMERIC(12,2) DEFAULT 0,
    received_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    verified_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    verified_at TIMESTAMPTZ,
    notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### purchases_purchase_receipt_item
```sql
CREATE TABLE purchases_purchase_receipt_item (
    id BIGSERIAL PRIMARY KEY,
    receipt_id BIGINT NOT NULL REFERENCES purchases_purchase_receipt(id) ON DELETE CASCADE,
    purchase_order_item_id BIGINT NOT NULL REFERENCES purchases_purchase_order_item(id) ON DELETE PROTECT,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    quantity NUMERIC(12,4) NOT NULL CHECK (quantity > 0),
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_price NUMERIC(12,4) NOT NULL,
    gst_rate NUMERIC(5,2) NOT NULL,
    discount_percent NUMERIC(5,2) DEFAULT 0,
    discount_amount NUMERIC(12,4) DEFAULT 0,
    taxable_amount NUMERIC(12,2) DEFAULT 0,
    tax_amount NUMERIC(12,2) DEFAULT 0,
    line_total NUMERIC(12,2) DEFAULT 0,
    batch_id BIGINT REFERENCES inventory_batch(id) ON DELETE PROTECT,
    
    CONSTRAINT pr_item_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL)
    )
);
```

### 7. GST

#### gst_gst_rate
```sql
CREATE TABLE gst_gst_rate (
    id BIGSERIAL PRIMARY KEY,
    hsn_code VARCHAR(20) UNIQUE NOT NULL,
    description VARCHAR(200) NOT NULL,
    cgst_rate NUMERIC(5,2) NOT NULL,
    sgst_rate NUMERIC(5,2) NOT NULL,
    igst_rate NUMERIC(5,2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    effective_from DATE NOT NULL,
    effective_to DATE
);
```

#### gst_gst_return
```sql
CREATE TABLE gst_gst_return (
    id BIGSERIAL PRIMARY KEY,
    return_type VARCHAR(10) NOT NULL CHECK (return_type IN ('GSTR1', 'GSTR3B')),
    financial_year VARCHAR(9) NOT NULL,
    period VARCHAR(20) NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'FILED', 'ERROR'
    )),
    data JSONB DEFAULT '{}',
    filed_at TIMESTAMPTZ,
    filed_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    acknowledgment_number VARCHAR(50) DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(return_type, financial_year, period)
);
```

### 8. Payments

#### payments_payment
```sql
CREATE TABLE payments_payment (
    id BIGSERIAL PRIMARY KEY,
    payment_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id BIGINT NOT NULL REFERENCES masters_customer(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'POSTED', 'CANCELLED'
    )),
    payment_date DATE NOT NULL DEFAULT CURRENT_DATE,
    payment_mode VARCHAR(20) NOT NULL CHECK (payment_mode IN (
        'CASH', 'CHEQUE', 'BANK_TRANSFER', 'UPI', 'CARD', 'OTHER'
    )),
    reference_number VARCHAR(100) DEFAULT '',
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    unallocated_amount NUMERIC(12,2) DEFAULT 0,
    notes TEXT DEFAULT '',
    received_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    posted_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    posted_at TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    cancelled_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    cancellation_reason TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### payments_payment_allocation
```sql
CREATE TABLE payments_payment_allocation (
    id BIGSERIAL PRIMARY KEY,
    payment_id BIGINT NOT NULL REFERENCES payments_payment(id) ON DELETE CASCADE,
    invoice_id BIGINT NOT NULL REFERENCES sales_invoice(id) ON DELETE PROTECT,
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    allocated_at TIMESTAMPTZ DEFAULT NOW(),
    allocated_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT
);
```

#### payments_customer_receivable
```sql
CREATE TABLE payments_customer_receivable (
    id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT UNIQUE NOT NULL REFERENCES masters_customer(id) ON DELETE CASCADE,
    total_outstanding NUMERIC(12,2) DEFAULT 0,
    last_invoice_date DATE,
    last_payment_date DATE,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### payments_expense
```sql
CREATE TABLE payments_expense (
    id BIGSERIAL PRIMARY KEY,
    expense_number VARCHAR(50) UNIQUE NOT NULL,
    category VARCHAR(20) NOT NULL CHECK (category IN (
        'LABOUR', 'POWER_GAS', 'RENT', 'TRANSPORT', 
        'MAINTENANCE', 'OFFICE', 'MARKETING', 'OTHER'
    )),
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    gst_amount NUMERIC(12,2) DEFAULT 0,
    description TEXT NOT NULL,
    vendor_name VARCHAR(200) DEFAULT '',
    vendor_gstin VARCHAR(15) DEFAULT '',
    reference_number VARCHAR(100) DEFAULT '',
    production_run_id BIGINT REFERENCES production_production_run(id) ON DELETE PROTECT,
    recorded_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### payments_cost_allocation
```sql
CREATE TABLE payments_cost_allocation (
    id BIGSERIAL PRIMARY KEY,
    production_run_id BIGINT NOT NULL REFERENCES production_production_run(id) ON DELETE CASCADE,
    expense_id BIGINT NOT NULL REFERENCES payments_expense(id) ON DELETE PROTECT,
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    allocated_at TIMESTAMPTZ DEFAULT NOW(),
    allocated_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT
);
```

### 9. Costing

#### costing_product_costing
```sql
CREATE TABLE costing_product_costing (
    id BIGSERIAL PRIMARY KEY,
    product_variant_id BIGINT UNIQUE NOT NULL REFERENCES masters_product_variant(id) ON DELETE CASCADE,
    raw_material_cost NUMERIC(12,4) DEFAULT 0,
    packaging_cost NUMERIC(12,4) DEFAULT 0,
    labour_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    power_gas_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    other_overhead_per_packet NUMERIC(12,4) DEFAULT 0,
    total_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    selling_price NUMERIC(12,2) DEFAULT 0,
    gross_contribution NUMERIC(12,4) DEFAULT 0,
    margin_percent NUMERIC(8,2) DEFAULT 0,
    last_calculated_at TIMESTAMPTZ,
    last_calculated_by_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    calculation_notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### costing_production_run_costing
```sql
CREATE TABLE costing_production_run_costing (
    id BIGSERIAL PRIMARY KEY,
    production_run_id BIGINT UNIQUE NOT NULL REFERENCES production_production_run(id) ON DELETE CASCADE,
    raw_material_cost NUMERIC(12,2) DEFAULT 0,
    packaging_cost NUMERIC(12,2) DEFAULT 0,
    total_material_cost NUMERIC(12,2) DEFAULT 0,
    labour_cost NUMERIC(12,2) DEFAULT 0,
    power_gas_cost NUMERIC(12,2) DEFAULT 0,
    other_overhead_cost NUMERIC(12,2) DEFAULT 0,
    total_overhead_cost NUMERIC(12,2) DEFAULT 0,
    waste_cost NUMERIC(12,2) DEFAULT 0,
    total_production_cost NUMERIC(12,2) DEFAULT 0,
    good_output NUMERIC(12,2) DEFAULT 0,
    cost_per_packet NUMERIC(12,4) DEFAULT 0,
    material_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    labour_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    power_gas_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    overhead_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    waste_cost_per_packet NUMERIC(12,4) DEFAULT 0,
    calculated_at TIMESTAMPTZ DEFAULT NOW(),
    calculated_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT
);
```

#### costing_material_detail
```sql
CREATE TABLE costing_material_detail (
    id BIGSERIAL PRIMARY KEY,
    costing_id BIGINT NOT NULL REFERENCES costing_production_run_costing(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN (
        'RAW_MATERIAL', 'PACKAGING_MATERIAL'
    )),
    raw_material_id BIGINT REFERENCES masters_raw_material(id) ON DELETE PROTECT,
    packaging_material_id BIGINT REFERENCES masters_packaging_material(id) ON DELETE PROTECT,
    quantity_consumed NUMERIC(20,4) NOT NULL,
    unit_id BIGINT NOT NULL REFERENCES masters_unit_of_measurement(id) ON DELETE PROTECT,
    unit_cost NUMERIC(20,4) NOT NULL,
    total_cost NUMERIC(12,2) NOT NULL,
    standard_quantity NUMERIC(20,4) NOT NULL,
    variance_quantity NUMERIC(20,4) NOT NULL,
    variance_cost NUMERIC(12,2) NOT NULL,
    
    CONSTRAINT costing_mat_ref CHECK (
        (item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL) OR
        (item_type = 'PACKAGING_MATERIAL' AND packaging_material_id IS NOT NULL)
    )
);
```

### 10. Reports

#### reports_report_definition
```sql
CREATE TABLE reports_report_definition (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    report_type VARCHAR(30) NOT NULL CHECK (report_type IN (
        'SALES_REGISTER', 'CUSTOMER_SALES', 'PRODUCT_SALES',
        'GST_OUTWARD', 'PURCHASE_REGISTER', 'RAW_MATERIAL_STOCK',
        'PACKAGING_STOCK', 'FINISHED_GOODS_STOCK', 'STOCK_LEDGER',
        'PRODUCTION_REGISTER', 'CONSUMPTION_VARIANCE', 'YIELD_VARIANCE',
        'WASTAGE_REPORT', 'PRODUCT_COSTING', 'PAYMENTS_COLLECTIONS',
        'CUSTOMER_OUTSTANDING', 'RECEIVABLE_AGEING'
    )),
    description TEXT DEFAULT '',
    default_filters JSONB DEFAULT '{}',
    columns JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT TRUE,
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### reports_report_execution
```sql
CREATE TABLE reports_report_execution (
    id BIGSERIAL PRIMARY KEY,
    report_definition_id BIGINT NOT NULL REFERENCES reports_report_definition(id) ON DELETE PROTECT,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'RUNNING', 'COMPLETED', 'FAILED'
    )),
    filters JSONB DEFAULT '{}',
    export_format VARCHAR(10) NOT NULL DEFAULT 'JSON' CHECK (export_format IN (
        'JSON', 'CSV', 'EXCEL', 'PDF'
    )),
    row_count INTEGER DEFAULT 0,
    file_path VARCHAR(500) DEFAULT '',
    error_message TEXT DEFAULT '',
    executed_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);
```

#### reports_scheduled_report
```sql
CREATE TABLE reports_scheduled_report (
    id BIGSERIAL PRIMARY KEY,
    report_definition_id BIGINT NOT NULL REFERENCES reports_report_definition(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    frequency VARCHAR(10) NOT NULL CHECK (frequency IN (
        'DAILY', 'WEEKLY', 'MONTHLY'
    )),
    day_of_week INTEGER CHECK (day_of_week BETWEEN 0 AND 6),
    day_of_month INTEGER CHECK (day_of_month BETWEEN 1 AND 31),
    time TIME NOT NULL,
    export_format VARCHAR(10) NOT NULL DEFAULT 'PDF' CHECK (export_format IN (
        'JSON', 'CSV', 'EXCEL', 'PDF'
    )),
    recipients JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT TRUE,
    last_run TIMESTAMPTZ,
    next_run TIMESTAMPTZ,
    created_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

### 11. Audit

#### audit_audit_log
```sql
CREATE TABLE audit_audit_log (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    user_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    action VARCHAR(20) NOT NULL CHECK (action IN (
        'CREATE', 'UPDATE', 'DELETE', 'APPROVE', 'REJECT',
        'POST', 'CANCEL', 'REVERSE', 'ALLOCATE', 'ADJUST',
        'LOGIN', 'LOGOUT', 'EXPORT', 'PRINT'
    )),
    entity_type VARCHAR(30) NOT NULL CHECK (entity_type IN (
        'USER', 'CUSTOMER', 'SUPPLIER', 'PRODUCT', 'PRODUCT_VARIANT',
        'RAW_MATERIAL', 'PACKAGING_MATERIAL', 'BOM', 'SALES_ORDER',
        'INVOICE', 'DISPATCH', 'SALES_RETURN', 'PURCHASE_ORDER',
        'PURCHASE_RECEIPT', 'PRODUCTION_RUN', 'STOCK_MOVEMENT',
        'STOCK_ADJUSTMENT', 'PAYMENT', 'PAYMENT_ALLOCATION',
        'EXPENSE', 'COST_ALLOCATION'
    )),
    entity_id BIGINT NOT NULL,
    entity_repr VARCHAR(200) NOT NULL,
    previous_values JSONB DEFAULT '{}',
    new_values JSONB DEFAULT '{}',
    changed_fields JSONB DEFAULT '[]',
    source_document_type VARCHAR(50) DEFAULT '',
    source_document_id BIGINT,
    source_document_ref VARCHAR(100) DEFAULT '',
    reason TEXT DEFAULT '',
    ip_address INET,
    user_agent TEXT DEFAULT '',
    
    CONSTRAINT audit_log_user_fkey FOREIGN KEY (user_id) REFERENCES accounts_user(id) ON DELETE PROTECT
);

CREATE INDEX idx_audit_entity ON audit_audit_log(entity_type, entity_id, timestamp DESC);
CREATE INDEX idx_audit_user ON audit_audit_log(user_id, timestamp DESC);
CREATE INDEX idx_audit_action ON audit_audit_log(action, timestamp DESC);
```

#### audit_business_event
```sql
CREATE TABLE audit_business_event (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    event_type VARCHAR(30) NOT NULL CHECK (event_type IN (
        'ORDER_RECEIVED', 'ORDER_APPROVED', 'ORDER_REJECTED',
        'INVOICE_GENERATED', 'INVOICE_POSTED', 'DISPATCH_CREATED',
        'PAYMENT_RECEIVED', 'PURCHASE_RECEIVED', 'PRODUCTION_STARTED',
        'PRODUCTION_COMPLETED', 'STOCK_LOW', 'VARIANCE_EXCEEDED'
    )),
    severity VARCHAR(10) NOT NULL DEFAULT 'INFO' CHECK (severity IN (
        'INFO', 'WARNING', 'CRITICAL'
    )),
    entity_type VARCHAR(30) DEFAULT '',
    entity_id BIGINT,
    entity_repr VARCHAR(200) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT DEFAULT '',
    metadata JSONB DEFAULT '{}',
    user_id BIGINT REFERENCES accounts_user(id) ON DELETE PROTECT,
    
    CONSTRAINT business_event_user_fkey FOREIGN KEY (user_id) REFERENCES accounts_user(id) ON DELETE PROTECT
);

CREATE INDEX idx_be_type_time ON audit_business_event(event_type, timestamp DESC);
CREATE INDEX idx_be_severity_time ON audit_business_event(severity, timestamp DESC);
```

#### audit_document_revision
```sql
CREATE TABLE audit_document_revision (
    id BIGSERIAL PRIMARY KEY,
    document_type VARCHAR(20) NOT NULL CHECK (document_type IN (
        'BOM', 'PRICE_LIST', 'CUSTOMER_CREDIT', 'PAYMENT_TERMS'
    )),
    document_id BIGINT NOT NULL,
    document_repr VARCHAR(200) NOT NULL,
    revision_number INTEGER NOT NULL,
    revised_by_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE PROTECT,
    revised_at TIMESTAMPTZ DEFAULT NOW(),
    snapshot JSONB NOT NULL,
    change_summary TEXT DEFAULT '',
    UNIQUE(document_type, document_id, revision_number)
);
```

## Key Design Decisions

### 1. Decimal Precision
- **Monetary**: `NUMERIC(12,2)` for amounts, `NUMERIC(20,4)` for unit costs
- **Quantities**: `NUMERIC(20,4)` for fractional quantities (kg, litres)
- **Percentages**: `NUMERIC(5,2)` for rates, `NUMERIC(8,2)` for variances

### 2. Generated Columns
- `total_cost = quantity * unit_cost` (material issues, waste)
- `consumption_variance_percent` (material issues)
- `consumption_variance_flagged` (material issues)
- `total_cost` (costing material details)

### 3. Check Constraints
- Item type reference integrity
- Quantity non-zero
- Positive amounts for payments/expenses
- Status enums at database level

### 4. Indexing Strategy
- Composite indexes for common query patterns
- Date-based indexes for time-series data
- Foreign key indexes implicit
- Partial indexes for status filtering

### 5. Soft Deletes
- `is_active` flags on master data
- Status fields on transactions
- No hard deletes for audit trail

### 6. Audit Trail
- Every business operation logged
- JSON fields for flexible change tracking
- Entity history queries supported
- Business event timeline

---

*This schema supports the complete manufacturing ERP workflow with financial correctness and full traceability.*