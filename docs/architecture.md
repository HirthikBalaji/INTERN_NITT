# Order-to-Audit ERP System - Architecture Document

## System Overview

The Order-to-Audit ERP System is a modular monolith built with Django (backend) and Next.js (frontend) that implements a complete manufacturing ERP for a South Indian packaged-food manufacturer.

## Architecture Patterns

### Modular Monolith
- Separate Django apps for each business domain
- Clear boundaries between modules
- Shared database with strict foreign key relationships
- Service layer for business logic separation

### Ledger-Based Inventory
- Immutable stock movements as source of truth
- Materialized balances for performance
- Atomic transactions with row-level locking
- Full traceability from source document to stock change

### Domain-Driven Design Elements
- Each Django app represents a bounded context
- Service classes encapsulate business logic
- Models are rich with behavior where appropriate
- Repository pattern via Django ORM

## Technology Stack

### Backend
- **Framework**: Django 4.2 LTS with Django REST Framework
- **Database**: PostgreSQL 15 with NUMERIC for financial data
- **API Documentation**: drf-spectacular (OpenAPI 3)
- **Background Jobs**: Celery with Redis
- **Authentication**: Token-based with role-based permissions

### Frontend
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript (strict mode)
- **Styling**: Tailwind CSS + shadcn/ui components
- **State Management**: TanStack Query for server state
- **Forms**: React Hook Form + Zod validation
- **Charts**: Recharts

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Reverse Proxy**: Nginx
- **Database**: PostgreSQL
- **Cache/Queue**: Redis

## Module Architecture

### 1. accounts - Authentication & Authorization
- Custom User model with roles
- Token authentication
- Role-based access control (RBAC)
- Salesman-Customer assignments for data isolation

### 2. masters - Master Data Management
- Products, variants, categories
- Customers, suppliers
- Raw & packaging materials
- Units of measurement with conversion
- Price lists

### 3. inventory - Core Inventory Engine
- StockLocation, InventoryItem (materialized balances)
- StockMovement (immutable ledger)
- Batch tracking
- StockAdjustment with authorization
- Weighted average cost valuation

### 4. production - Manufacturing Operations
- BillOfMaterials with versioning
- BOMItem (raw & packaging materials)
- ProductionRun workflow
- ProductionMaterialIssue (actual vs standard)
- ProductionOutput & ProductionWaste
- Variance calculation & flagging

### 5. sales - Sales Order to Dispatch
- SalesOrder lifecycle (DRAFT → SUBMITTED → APPROVED → INVOICED → DISPATCHED)
- SalesApproval workflow
- Invoice generation with GST
- Dispatch with inventory reduction
- SalesReturn processing

### 6. purchases - Procurement
- PurchaseOrder management
- PurchaseReceipt with batch creation
- Automatic inventory posting
- Weighted average cost updates

### 7. gst - GST Compliance
- GST rate management by HSN
- Invoice GST calculation (CGST/SGST/IGST)
- GSTR-1 & GSTR-3B report generation
- Intra/Inter-state determination

### 8. payments - Receivables & Expenses
- Payment recording & allocation
- CustomerReceivable with ageing
- Expense tracking with cost allocation
- FIFO auto-allocation

### 9. costing - Product & Run Costing
- ProductionRunCosting with full breakdown
- ProductCosting for standard costs
- BOM vs actual cost comparison
- Margin analysis

### 10. reports - Business Intelligence
- 17 standard report types
- Filterable by date, customer, product, etc.
- CSV, Excel, PDF export
- GSTR-1/3B structured data

### 11. audit - Compliance & Traceability
- AuditLog for all critical operations
- BusinessEvent for timeline views
- DocumentRevision for key documents
- Entity history queries

## Database Design Principles

### Financial Precision
- All monetary fields: `DecimalField(max_digits=12-20, decimal_places=2-4)`
- PostgreSQL `NUMERIC` type
- Python `Decimal` for all calculations
- Explicit rounding with `ROUND_HALF_UP`

### Referential Integrity
- Foreign keys for all relationships
- `PROTECT` deletion for master data
- `CASCADE` for dependent transaction lines
- Database constraints for business rules

### Indexing Strategy
- Composite indexes for common query patterns
- Date-based partitioning for high-volume tables
- Partial indexes for status filtering

### Concurrency Control
- `select_for_update()` for inventory operations
- Atomic transactions for multi-table operations
- Optimistic locking where appropriate

## API Design

### RESTful Conventions
- Plural resource names: `/api/masters/products/`
- Standard HTTP methods
- Consistent response envelopes
- Pagination with `PageNumberPagination`

### Error Handling
- Standardized error responses
- Validation errors with field details
- Appropriate HTTP status codes

### Security
- Token authentication required
- Permission classes per viewset
- Object-level permissions
- Rate limiting on auth endpoints

## Data Flow

### Sales Loop
```
Salesman creates order (DRAFT)
    → Submits for approval (SUBMITTED)
    → Admin verifies stock & approves (APPROVED)
    → Admin generates GST invoice (INVOICED)
    → Admin creates dispatch (DISPATCHED)
    → StockMovement: FINISHED_GOOD -qty
    → Customer makes payment
    → PaymentAllocation → CustomerReceivable update
```

### Production Loop
```
Supplier purchase receipt
    → StockMovement: RAW_MATERIAL +qty (weighted avg cost update)
    → Supervisor creates ProductionRun (loads BOM)
    → Supervisor issues materials (validates stock)
    → StockMovement: RAW_MATERIAL -qty, PACKAGING -qty
    → Supervisor records output
    → StockMovement: FINISHED_GOOD +qty
    → Variance calculated & flagged
    → Costing calculated per packet
```

## Security Architecture

### Authentication
- Django REST Framework TokenAuthentication
- SessionAuthentication for admin panel
- Password hashing with PBKDF2
- Rate limiting on login endpoints

### Authorization
- Role-based permissions (5 roles)
- Object-level access control
- Salesman data isolation via assignments
- Auditor read-only enforcement

### Data Protection
- HTTPS in production
- Secure cookie settings
- CSRF protection
- CORS restrictions
- SQL injection prevention via ORM
- XSS prevention via React auto-escaping

## Scalability Considerations

### Current Design
- Modular monolith for simplicity
- Shared database with connection pooling
- Celery for async operations
- Redis for caching & queue

### Future Enhancements
- Read replicas for reporting
- Database partitioning for stock movements
- Event sourcing for audit trail
- Microservice extraction if needed

## Deployment Architecture

### Development
- Docker Compose with hot reload
- Shared volumes for code
- Separate containers per service

### Production
- Nginx reverse proxy
- Gunicorn for Django
- Next.js standalone build
- PostgreSQL with replication
- Redis cluster
- Load balancer

## Monitoring & Observability

### Logging
- Structured JSON logging
- Request/response logging
- Audit trail in database
- Error tracking

### Health Checks
- Database connectivity
- Redis connectivity
- API endpoint health
- Celery worker status

## Integration Points

### External Systems
- GST portal (future)
- Banking APIs (future)
- Email/SMS notifications (future)
- Barcode scanners (future)

### Data Import/Export
- CSV/Excel for master data
- PDF for invoices & reports
- API for third-party integration

---

*This architecture supports the complete Order-to-Audit workflow with manufacturing-grade inventory, traceability, and financial correctness.*