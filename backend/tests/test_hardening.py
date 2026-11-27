"""Regression tests for production hardening.

Covers:
- health/readiness probes
- change-password route and behaviour
- backend RBAC matrix (backend is the authorization boundary)
- salesman assigned-customer isolation
- posted-document immutability
- atomic document numbering
- inventory sign constraints
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from apps.accounts.models import Role, SalesmanCustomerAssignment, User
from apps.core.sequences import DocumentSequence
from apps.inventory.models import (
    Batch,
    InventoryItem,
    ProductVariant,
    RawMaterial,
    StockLocation,
    StockMovement,
    UnitOfMeasurement,
)
from apps.masters.models import Customer, Product, ProductCategory


pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def users():
    return {
        'owner': User.objects.create_user(
            username='owner', email='owner@test.com', password='Passw0rd!23', role=Role.OWNER
        ),
        'admin': User.objects.create_user(
            username='admin', email='admin@test.com', password='Passw0rd!23', role=Role.FACTORY_ADMIN
        ),
        'accountant': User.objects.create_user(
            username='accountant', email='acc@test.com', password='Passw0rd!23', role=Role.ACCOUNTANT
        ),
        'supervisor': User.objects.create_user(
            username='supervisor', email='sup@test.com', password='Passw0rd!23', role=Role.PRODUCTION_SUPERVISOR
        ),
        'salesman_a': User.objects.create_user(
            username='salesman_a', email='sman_a@test.com', password='Passw0rd!23', role=Role.SALESMAN
        ),
        'salesman_b': User.objects.create_user(
            username='salesman_b', email='sman_b@test.com', password='Passw0rd!23', role=Role.SALESMAN
        ),
    }


@pytest.fixture
def masters():
    kg = UnitOfMeasurement.objects.create(
        code='kg', name='Kilogram', is_base=True, category='WEIGHT', conversion_factor=Decimal('1')
    )
    pcs = UnitOfMeasurement.objects.create(
        code='pcs', name='Pieces', is_base=True, category='COUNT', conversion_factor=Decimal('1')
    )
    flour = RawMaterial.objects.create(code='FLOUR', name='Flour', unit=kg, current_avg_cost=Decimal('40'))
    category = ProductCategory.objects.create(name='Snacks')
    product = Product.objects.create(code='SNK', name='Snacks', category=category, unit=pcs)
    variant = ProductVariant.objects.create(
        product=product, code='SNK-200', name='Snacks 200g', unit=pcs, weight=Decimal('200')
    )
    location = StockLocation.objects.create(code='WH1', name='Warehouse')
    customer_a = Customer.objects.create(
        code='C-A',
        name='Customer A',
        state='Tamil Nadu',
        address='Address A',
        city='City A',
        pincode='620001',
        phone='9000000001',
    )
    customer_b = Customer.objects.create(
        code='C-B',
        name='Customer B',
        state='Karnataka',
        address='Address B',
        city='City B',
        pincode='560001',
        phone='9000000002',
    )
    return {
        'kg': kg,
        'pcs': pcs,
        'flour': flour,
        'variant': variant,
        'location': location,
        'customer_a': customer_a,
        'customer_b': customer_b,
    }


# ---------------------------------------------------------------------------
# Operational probes
# ---------------------------------------------------------------------------

def test_health_endpoint_is_public(client):
    response = client.get('/health/')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_ready_endpoint_reports_dependency_checks(client):
    response = client.get('/ready/')
    assert response.status_code in {200, 503}
    payload = response.json()
    assert 'database' in payload['checks']
    assert 'redis' in payload['checks']


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

def test_login_returns_token_and_user(api_client, users):
    response = api_client.post(
        '/api/auth/login/',
        {'email': 'owner@test.com', 'password': 'Passw0rd!23'},
        format='json',
    )
    assert response.status_code == 200
    body = response.json()
    assert body['token']
    assert body['user']['role'] == Role.OWNER


def test_login_rejects_invalid_credentials(api_client, users):
    response = api_client.post(
        '/api/auth/login/',
        {'email': 'owner@test.com', 'password': 'wrong-password'},
        format='json',
    )
    assert response.status_code == 401


def test_change_password_route_works_for_authenticated_user(api_client, users):
    user = users['salesman_a']
    api_client.force_authenticate(user=user)

    response = api_client.post(
        '/api/auth/change-password/',
        {
            'old_password': 'Passw0rd!23',
            'new_password': 'N3wPassword!45',
            'new_password_confirm': 'N3wPassword!45',
        },
        format='json',
    )
    assert response.status_code == 200
    user.refresh_from_db()
    assert user.check_password('N3wPassword!45')


def test_change_password_rejects_wrong_current_password(api_client, users):
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.post(
        '/api/auth/change-password/',
        {
            'old_password': 'not-the-password',
            'new_password': 'N3wPassword!45',
            'new_password_confirm': 'N3wPassword!45',
        },
        format='json',
    )
    assert response.status_code == 400


def test_change_password_requires_authentication(api_client):
    response = api_client.post(
        '/api/auth/change-password/',
        {
            'old_password': 'Passw0rd!23',
            'new_password': 'N3wPassword!45',
            'new_password_confirm': 'N3wPassword!45',
        },
        format='json',
    )
    assert response.status_code in {401, 403}


# ---------------------------------------------------------------------------
# RBAC matrix
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    'role_key,expected_status',
    [
        ('owner', 200),
        ('admin', 200),
        ('accountant', 200),
        ('supervisor', 200),
        ('salesman_a', 200),
    ],
)
def test_authenticated_roles_can_read_products(api_client, users, role_key, expected_status):
    api_client.force_authenticate(user=users[role_key])
    response = api_client.get('/api/masters/products/')
    assert response.status_code == expected_status


def test_anonymous_cannot_read_api(api_client):
    response = api_client.get('/api/masters/products/')
    assert response.status_code in {401, 403}


def test_salesman_cannot_read_purchase_orders(api_client, users):
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.get('/api/purchases/orders/')
    assert response.status_code == 403


def test_salesman_cannot_read_payments(api_client, users):
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.get('/api/payments/payments/')
    assert response.status_code == 403


def test_production_supervisor_cannot_read_sales_orders(api_client, users):
    api_client.force_authenticate(user=users['supervisor'])
    response = api_client.get('/api/sales/orders/')
    assert response.status_code == 403


def test_production_supervisor_cannot_read_payments(api_client, users):
    api_client.force_authenticate(user=users['supervisor'])
    response = api_client.get('/api/payments/payments/')
    assert response.status_code == 403


def test_accountant_cannot_create_payment(api_client, users):
    api_client.force_authenticate(user=users['accountant'])
    response = api_client.post(
        '/api/payments/payments/',
        {
            'customer': 1,
            'payment_date': str(date.today()),
            'payment_mode': 'CASH',
            'amount': '100.00',
        },
        format='json',
    )
    assert response.status_code == 403


def test_accountant_cannot_create_expense(api_client, users):
    api_client.force_authenticate(user=users['accountant'])
    response = api_client.post(
        '/api/payments/expenses/',
        {
            'category': 'LABOUR',
            'date': str(date.today()),
            'amount': '100.00',
            'description': 'test',
        },
        format='json',
    )
    assert response.status_code == 403


def test_accountant_cannot_write_gst_rate(api_client, users):
    api_client.force_authenticate(user=users['accountant'])
    response = api_client.post(
        '/api/gst/rates/',
        {'hsn_code': '1905', 'description': 'Snacks', 'cgst_rate': '2.5', 'sgst_rate': '2.5'},
        format='json',
    )
    assert response.status_code == 403


def test_accountant_cannot_modify_audit_log(api_client, users):
    api_client.force_authenticate(user=users['accountant'])
    response = api_client.post('/api/audit/logs/', {'action': 'CREATE'}, format='json')
    assert response.status_code in {403, 405}


def test_salesman_cannot_manage_users(api_client, users):
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.get('/api/auth/users/')
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Salesman data isolation
# ---------------------------------------------------------------------------

def test_salesman_only_sees_assigned_customers(api_client, users, masters):
    salesman_a = users['salesman_a']
    SalesmanCustomerAssignment.objects.create(
        salesman=salesman_a,
        customer=masters['customer_a'],
        assigned_by=users['admin'],
    )

    api_client.force_authenticate(user=salesman_a)
    response = api_client.get('/api/masters/customers/')
    assert response.status_code == 200

    ids = {row['id'] for row in response.json()['results']}
    assert masters['customer_a'].id in ids
    assert masters['customer_b'].id not in ids


def test_salesman_cannot_read_unassigned_customer_detail(api_client, users, masters):
    SalesmanCustomerAssignment.objects.create(
        salesman=users['salesman_a'],
        customer=masters['customer_a'],
        assigned_by=users['admin'],
    )
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.get(f"/api/masters/customers/{masters['customer_b'].id}/")
    assert response.status_code == 404


def test_salesman_created_customer_is_auto_assigned(api_client, users):
    api_client.force_authenticate(user=users['salesman_a'])
    response = api_client.post(
        '/api/masters/customers/',
        {
            'code': 'C-NEW',
            'name': 'New Customer',
            'state': 'Tamil Nadu',
            'address': 'Address',
            'city': 'City',
            'pincode': '620001',
            'phone': '9000000009',
        },
        format='json',
    )
    assert response.status_code == 201
    customer = Customer.objects.get(code='C-NEW')
    assert SalesmanCustomerAssignment.objects.filter(
        salesman=users['salesman_a'], customer=customer, is_active=True
    ).exists()


# ---------------------------------------------------------------------------
# Immutability of posted documents
# ---------------------------------------------------------------------------

def test_posted_payment_cannot_be_updated_or_deleted(api_client, users, masters):
    from apps.payments.models import Payment

    payment = Payment.objects.create(
        payment_number='PMT-TEST-1',
        customer=masters['customer_a'],
        status='POSTED',
        payment_date=date.today(),
        payment_mode='CASH',
        amount=Decimal('100.00'),
        unallocated_amount=Decimal('100.00'),
        received_by=users['admin'],
    )

    api_client.force_authenticate(user=users['admin'])
    update = api_client.patch(
        f'/api/payments/payments/{payment.id}/',
        {'amount': '50.00', 'notes': 'tampered'},
        format='json',
    )
    assert update.status_code == 400

    delete = api_client.delete(f'/api/payments/payments/{payment.id}/')
    assert delete.status_code == 400

    payment.refresh_from_db()
    assert payment.amount == Decimal('100.00')


def test_completed_production_run_cannot_be_updated(api_client, users, masters):
    from apps.production.models import BillOfMaterials, BOMItem, ProductionRun

    kg = masters['kg']
    flour = masters['flour']
    bom = BillOfMaterials.objects.create(
        product_variant=masters['variant'],
        version='1',
        batch_size=Decimal('1'),
        batch_unit=masters['pcs'],
        effective_from=date.today(),
        created_by=users['supervisor'],
    )
    BOMItem.objects.create(
        bom=bom,
        item_type='RAW_MATERIAL',
        raw_material=flour,
        quantity=Decimal('1'),
        unit=kg,
    )
    run = ProductionRun.objects.create(
        run_number='PRN-TEST-1',
        product_variant=masters['variant'],
        bom=bom,
        planned_quantity=Decimal('10'),
        planned_date=date.today(),
        status='COMPLETED',
        created_by=users['supervisor'],
    )

    api_client.force_authenticate(user=users['supervisor'])
    response = api_client.patch(
        f'/api/production/runs/{run.id}/',
        {'planned_quantity': '999'},
        format='json',
    )
    assert response.status_code == 400
    run.refresh_from_db()
    assert run.planned_quantity == Decimal('10')


# ---------------------------------------------------------------------------
# Document numbering
# ---------------------------------------------------------------------------

def test_document_sequence_is_monotonic_and_unique():
    values = [DocumentSequence.next('TESTDOC') for _ in range(50)]
    assert len(set(values)) == 50
    assert values == sorted(values)


def test_document_sequence_scopes_are_independent():
    first = DocumentSequence.next('SCOPED', '2026-27')
    second = DocumentSequence.next('SCOPED', '2027-28')
    assert first != second
    assert '2026-27' in first
    assert '2027-28' in second


# ---------------------------------------------------------------------------
# Inventory constraints
# ---------------------------------------------------------------------------

def test_stock_movement_zero_quantity_is_rejected(users, masters):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StockMovement.objects.create(
                movement_number='STK-INVALID-1',
                date=date.today(),
                movement_type='PURCHASE_RECEIPT',
                source_document_type='MANUAL',
                source_document_id=1,
                source_document_ref='MANUAL-1',
                item_type='RAW_MATERIAL',
                raw_material=masters['flour'],
                quantity=Decimal('0'),
                unit=masters['kg'],
                location=masters['location'],
                created_by=users['admin'],
            )


def test_stock_movement_sign_must_match_type(users, masters):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StockMovement.objects.create(
                movement_number='STK-INVALID-2',
                date=date.today(),
                movement_type='PRODUCTION_ISSUE',
                source_document_type='MANUAL',
                source_document_id=1,
                source_document_ref='MANUAL-1',
                item_type='RAW_MATERIAL',
                raw_material=masters['flour'],
                quantity=Decimal('5'),  # issues must be negative
                unit=masters['kg'],
                location=masters['location'],
                created_by=users['admin'],
            )


def test_inventory_item_reference_must_match_item_type(users, masters):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            InventoryItem.objects.create(
                item_type='RAW_MATERIAL',
                product_variant=masters['variant'],
                location=masters['location'],
                current_quantity=Decimal('1'),
            )


def test_duplicate_inventory_balance_is_rejected(users, masters):
    InventoryItem.objects.create(
        item_type='RAW_MATERIAL',
        raw_material=masters['flour'],
        location=masters['location'],
        current_quantity=Decimal('5'),
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            InventoryItem.objects.create(
                item_type='RAW_MATERIAL',
                raw_material=masters['flour'],
                location=masters['location'],
                current_quantity=Decimal('5'),
            )
