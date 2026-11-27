#!/usr/bin/env python
"""
Benchmark seed data script for Order-to-Audit ERP System.

This script creates all the master data and opening stock required
for the mandatory benchmark scenario.
"""
import os
import sys
import django
from decimal import Decimal
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, '/app')

django.setup()

from django.contrib.auth import get_user_model
from apps.accounts.models import Role, SalesmanCustomerAssignment
from apps.masters.models import (
    UnitOfMeasurement, ProductCategory, Product, ProductVariant,
    Customer, Supplier, RawMaterial, PackagingMaterial,
    PriceList, ProductPrice
)
from apps.inventory.models import StockLocation, InventoryItem, StockMovement
from apps.production.models import BillOfMaterials, BOMItem
from apps.inventory.services import InventoryService

User = get_user_model()


def create_units():
    """Create units of measurement."""
    units_data = [
        # Base units
        {'code': 'kg', 'name': 'Kilogram', 'base_unit': None, 'conversion_factor': '1', 'is_base': True, 'category': 'WEIGHT'},
        {'code': 'g', 'name': 'Gram', 'base_unit': 'kg', 'conversion_factor': '0.001', 'is_base': False, 'category': 'WEIGHT'},
        {'code': 'l', 'name': 'Litre', 'base_unit': None, 'conversion_factor': '1', 'is_base': True, 'category': 'VOLUME'},
        {'code': 'ml', 'name': 'Millilitre', 'base_unit': 'l', 'conversion_factor': '0.001', 'is_base': False, 'category': 'VOLUME'},
        {'code': 'pcs', 'name': 'Pieces', 'base_unit': None, 'conversion_factor': '1', 'is_base': True, 'category': 'COUNT'},
        {'code': 'pkt', 'name': 'Packets', 'base_unit': 'pcs', 'conversion_factor': '1', 'is_base': False, 'category': 'COUNT'},
        {'code': 'ctn', 'name': 'Cartons', 'base_unit': 'pcs', 'conversion_factor': '20', 'is_base': False, 'category': 'PACKAGING'},
    ]
    
    created = {}
    for u in units_data:
        base = None
        if u['base_unit']:
            base = created.get(u['base_unit'])
        
        unit, _ = UnitOfMeasurement.objects.get_or_create(
            code=u['code'],
            defaults={
                'name': u['name'],
                'base_unit': base,
                'conversion_factor': Decimal(u['conversion_factor']),
                'is_base': u['is_base'],
                'category': u['category'],
            }
        )
        created[u['code']] = unit
    
    return created


def create_product_category():
    """Create product categories."""
    category, _ = ProductCategory.objects.get_or_create(
        name='Snacks',
        defaults={'description': 'Packaged South Indian Snacks', 'is_active': True}
    )
    return category


def create_products(category):
    """Create products and variants."""
    # Murukku product
    product, _ = Product.objects.get_or_create(
        code='MRK',
        defaults={
            'name': 'Murukku',
            'category': category,
            'description': 'Traditional South Indian savory snack',
            'hsn_code': '190590',
            'gst_rate': Decimal('5.00'),
            'unit': UnitOfMeasurement.objects.get(code='pkt'),
            'is_active': True,
        }
    )
    
    # Murukku 200g variant
    variant, _ = ProductVariant.objects.get_or_create(
        product=product,
        code='MRK-200',
        defaults={
            'name': 'Murukku 200g',
            'weight': Decimal('200'),
            'unit': UnitOfMeasurement.objects.get(code='pkt'),
            'packets_per_carton': 20,
            'is_active': True,
        }
    )
    
    return product, variant


def create_customers():
    """Create customers."""
    customers_data = [
        {
            'code': 'RET-A',
            'name': 'Retailer A',
            'gstin': '33ABCDE1234F1Z5',
            'pan': 'ABCDE1234F',
            'address': '123 Main Street, T Nagar',
            'city': 'Chennai',
            'state': 'Tamil Nadu',
            'pincode': '600017',
            'phone': '9876543210',
            'email': 'retailer.a@example.com',
            'credit_limit': Decimal('50000'),
            'payment_terms_days': 30,
        },
        {
            'code': 'DIST-B',
            'name': 'Distributor B',
            'gstin': '29FGHIJ5678K2Z6',
            'pan': 'FGHIJ5678K',
            'address': '456 Commercial Road, Koramangala',
            'city': 'Bangalore',
            'state': 'Karnataka',
            'pincode': '560034',
            'phone': '9876543211',
            'email': 'distributor.b@example.com',
            'credit_limit': Decimal('200000'),
            'payment_terms_days': 45,
        },
    ]
    
    created = {}
    for c in customers_data:
        customer, _ = Customer.objects.get_or_create(code=c['code'], defaults=c)
        created[c['code']] = customer
    
    return created


def create_supplier():
    """Create supplier."""
    supplier, _ = Supplier.objects.get_or_create(
        code='SUP-001',
        defaults={
            'name': 'Quality Flours & Oils Ltd',
            'gstin': '33SUPPL1234F1Z5',
            'address': '789 Industrial Estate, Ambattur',
            'city': 'Chennai',
            'state': 'Tamil Nadu',
            'pincode': '600058',
            'phone': '9876543212',
            'email': 'supplies@qualityflours.com',
            'contact_person': 'Mr. Rajesh',
            'payment_terms_days': 30,
        }
    )
    return supplier


def create_raw_materials(units):
    """Create raw materials with opening avg costs."""
    materials_data = [
        {
            'code': 'RM-FLOUR',
            'name': 'Flour (Rice/Urad Mix)',
            'unit': units['kg'],
            'current_avg_cost': Decimal('42.0000'),  # Opening rate ₹42/kg
            'reorder_level': Decimal('50'),
        },
        {
            'code': 'RM-OIL',
            'name': 'Cooking Oil',
            'unit': units['l'],
            'current_avg_cost': Decimal('140.0000'),
            'reorder_level': Decimal('10'),
        },
        {
            'code': 'RM-SPICE',
            'name': 'Salt and Spice Mix',
            'unit': units['kg'],
            'current_avg_cost': Decimal('200.0000'),
            'reorder_level': Decimal('2'),
        },
    ]
    
    created = {}
    for m in materials_data:
        material, _ = RawMaterial.objects.get_or_create(code=m['code'], defaults=m)
        created[m['code']] = material
    
    return created


def create_packaging_materials(units):
    """Create packaging materials with opening avg costs."""
    materials_data = [
        {
            'code': 'PKG-POUCH',
            'name': '200g Pouch',
            'unit': units['pcs'],
            'current_avg_cost': Decimal('2.5000'),
            'reorder_level': Decimal('1000'),
        },
        {
            'code': 'PKG-CARTON',
            'name': 'Carton (20 packets)',
            'unit': units['ctn'],
            'current_avg_cost': Decimal('15.0000'),
            'reorder_level': Decimal('20'),
        },
    ]
    
    created = {}
    for m in materials_data:
        material, _ = PackagingMaterial.objects.get_or_create(code=m['code'], defaults=m)
        created[m['code']] = material
    
    return created


def create_price_list(variant):
    """Create price list and product prices."""
    price_list, _ = PriceList.objects.get_or_create(
        name='Standard Retail Price',
        defaults={
            'description': 'Standard selling prices for retail customers',
            'is_default': True,
            'effective_from': date.today(),
            'is_active': True,
        }
    )
    
    ProductPrice.objects.get_or_create(
        price_list=price_list,
        product_variant=variant,
        defaults={
            'price': Decimal('50.00'),
            'currency': 'INR',
        }
    )
    
    return price_list


def create_users(customers):
    """Create demo users for all roles."""
    users_data = [
        {
            'username': 'owner',
            'email': 'owner@nit-snacks.com',
            'first_name': 'Owner',
            'last_name': 'Demo',
            'role': Role.OWNER,
            'password': 'demo123',
        },
        {
            'username': 'admin',
            'email': 'admin@nit-snacks.com',
            'first_name': 'Factory',
            'last_name': 'Admin',
            'role': Role.FACTORY_ADMIN,
            'password': 'demo123',
        },
        {
            'username': 'supervisor',
            'email': 'supervisor@nit-snacks.com',
            'first_name': 'Production',
            'last_name': 'Supervisor',
            'role': Role.PRODUCTION_SUPERVISOR,
            'password': 'demo123',
        },
        {
            'username': 'accountant',
            'email': 'accountant@nit-snacks.com',
            'first_name': 'Accountant',
            'last_name': 'Demo',
            'role': Role.ACCOUNTANT,
            'password': 'demo123',
        },
        {
            'username': 'salesman_a',
            'email': 'salesman.a@nit-snacks.com',
            'first_name': 'Salesman',
            'last_name': 'A',
            'role': Role.SALESMAN,
            'password': 'demo123',
        },
        {
            'username': 'salesman_b',
            'email': 'salesman.b@nit-snacks.com',
            'first_name': 'Salesman',
            'last_name': 'B',
            'role': Role.SALESMAN,
            'password': 'demo123',
        },
    ]
    
    created = {}
    for u in users_data:
        password = u.pop('password')
        user, created_flag = User.objects.get_or_create(
            username=u['username'],
            defaults=u
        )
        if created_flag:
            user.set_password(password)
            user.save()
        created[u['username']] = user
    
    # Assign customers to salesmen
    SalesmanCustomerAssignment.objects.get_or_create(
        salesman=created['salesman_a'],
        customer=customers['RET-A'],
        defaults={'assigned_by': created['admin'], 'is_active': True}
    )
    
    SalesmanCustomerAssignment.objects.get_or_create(
        salesman=created['salesman_b'],
        customer=customers['DIST-B'],
        defaults={'assigned_by': created['admin'], 'is_active': True}
    )
    
    return created


def create_stock_location():
    """Create default stock location."""
    location, _ = StockLocation.objects.get_or_create(
        code='MAIN',
        defaults={'name': 'Main Warehouse', 'description': 'Primary storage location', 'is_active': True}
    )
    return location


def create_bom(variant, raw_materials, packaging_materials, units):
    """Create Bill of Materials for Murukku 200g."""
    # BOM for 200 packets per batch
    bom, created = BillOfMaterials.objects.get_or_create(
        product_variant=variant,
        version=1,
        defaults={
            'batch_size': Decimal('200'),
            'batch_unit': units['pkt'],
            'effective_from': date.today(),
            'is_active': True,
            'yield_percent': Decimal('100'),
            'tolerance_percent': Decimal('3'),
            'notes': 'Standard BOM for Murukku 200g - 200 packets per batch',
            'created_by': User.objects.get(username='admin'),
            'approved_by': User.objects.get(username='owner'),
        }
    )
    
    if created:
        # BOM Items
        # Raw Materials
        BOMItem.objects.get_or_create(
            bom=bom,
            item_type='RAW_MATERIAL',
            raw_material=raw_materials['RM-FLOUR'],
            defaults={
                'quantity': Decimal('40'),  # 40 kg
                'unit': units['kg'],
                'is_optional': False,
            }
        )
        
        BOMItem.objects.get_or_create(
            bom=bom,
            item_type='RAW_MATERIAL',
            raw_material=raw_materials['RM-OIL'],
            defaults={
                'quantity': Decimal('10'),  # 10 litres
                'unit': units['l'],
                'is_optional': False,
            }
        )
        
        BOMItem.objects.get_or_create(
            bom=bom,
            item_type='RAW_MATERIAL',
            raw_material=raw_materials['RM-SPICE'],
            defaults={
                'quantity': Decimal('1.2'),  # 1.2 kg
                'unit': units['kg'],
                'is_optional': False,
            }
        )
        
        # Packaging Materials
        BOMItem.objects.get_or_create(
            bom=bom,
            item_type='PACKAGING_MATERIAL',
            packaging_material=packaging_materials['PKG-POUCH'],
            defaults={
                'quantity': Decimal('200'),  # 200 pouches
                'unit': units['pcs'],
                'is_optional': False,
            }
        )
        
        BOMItem.objects.get_or_create(
            bom=bom,
            item_type='PACKAGING_MATERIAL',
            packaging_material=packaging_materials['PKG-CARTON'],
            defaults={
                'quantity': Decimal('10'),  # 10 cartons
                'unit': units['ctn'],
                'is_optional': False,
            }
        )
    
    return bom


def create_opening_stock(location, raw_materials, packaging_materials, variant):
    """Create opening stock balances."""
    opening_data = [
        # Raw Materials
        {
            'item_type': 'RAW_MATERIAL',
            'raw_material': raw_materials['RM-FLOUR'],
            'quantity': Decimal('100'),  # 100 kg
            'unit_cost': Decimal('42.0000'),
        },
        {
            'item_type': 'RAW_MATERIAL',
            'raw_material': raw_materials['RM-OIL'],
            'quantity': Decimal('30'),  # 30 L
            'unit_cost': Decimal('140.0000'),
        },
        {
            'item_type': 'RAW_MATERIAL',
            'raw_material': raw_materials['RM-SPICE'],
            'quantity': Decimal('5'),  # 5 kg
            'unit_cost': Decimal('200.0000'),
        },
        # Packaging Materials
        {
            'item_type': 'PACKAGING_MATERIAL',
            'packaging_material': packaging_materials['PKG-POUCH'],
            'quantity': Decimal('500'),  # 500 pieces
            'unit_cost': Decimal('2.5000'),
        },
        {
            'item_type': 'PACKAGING_MATERIAL',
            'packaging_material': packaging_materials['PKG-CARTON'],
            'quantity': Decimal('30'),  # 30 cartons
            'unit_cost': Decimal('15.0000'),
        },
        # Finished Goods
        {
            'item_type': 'FINISHED_GOOD',
            'product_variant': variant,
            'quantity': Decimal('50'),  # 50 packets
            'unit_cost': Decimal('30.0000'),  # Approximate
        },
    ]
    
    admin_user = User.objects.get(username='admin')
    
    for stock in opening_data:
        # Create inventory item
        filters = {'item_type': stock['item_type'], 'location': location}
        if stock['item_type'] == 'RAW_MATERIAL':
            filters['raw_material'] = stock['raw_material']
        elif stock['item_type'] == 'PACKAGING_MATERIAL':
            filters['packaging_material'] = stock['packaging_material']
        else:
            filters['product_variant'] = stock['product_variant']
        
        item, created = InventoryItem.objects.get_or_create(
            **filters,
            defaults={
                'current_quantity': stock['quantity'],
                'current_value': stock['quantity'] * stock['unit_cost'],
                'avg_cost': stock['unit_cost'],
            }
        )
        
        if created:
            # Create opening stock movement
            movement = StockMovement.objects.create(
                movement_number=InventoryService.generate_movement_number('OPN'),
                date=timezone.now(),
                movement_type='POSITIVE_ADJUSTMENT',
                source_document_type='MANUAL',
                source_document_id=0,
                source_document_ref='OPENING-STOCK',
                item_type=stock['item_type'],
                raw_material=stock.get('raw_material'),
                packaging_material=stock.get('packaging_material'),
                product_variant=stock.get('product_variant'),
                quantity=stock['quantity'],
                unit=stock.get('unit_cost') and (
                    stock['raw_material'].unit if stock['item_type'] == 'RAW_MATERIAL' else
                    stock['packaging_material'].unit if stock['item_type'] == 'PACKAGING_MATERIAL' else
                    stock['product_variant'].unit
                ),
                unit_cost=stock['unit_cost'],
                total_value=stock['quantity'] * stock['unit_cost'],
                location=location,
                created_by=admin_user,
                approved_by=admin_user,
                approved_at=timezone.now(),
                remarks='Opening stock for benchmark scenario',
                is_posted=True,
                posted_at=timezone.now(),
            )
            
            # Update inventory item
            item.current_quantity = stock['quantity']
            item.current_value = stock['quantity'] * stock['unit_cost']
            item.avg_cost = stock['unit_cost']
            item.last_movement_date = timezone.now()
            item.save()


# Import timezone
from django.utils import timezone


def main():
    """Main seed function."""
    print("Starting benchmark seed data creation...")
    
    # Create all master data
    print("Creating units of measurement...")
    units = create_units()
    
    print("Creating product category...")
    category = create_product_category()
    
    print("Creating products...")
    product, variant = create_products(category)
    
    print("Creating customers...")
    customers = create_customers()
    
    print("Creating supplier...")
    supplier = create_supplier()
    
    print("Creating raw materials...")
    raw_materials = create_raw_materials(units)
    
    print("Creating packaging materials...")
    packaging_materials = create_packaging_materials(units)
    
    print("Creating price list...")
    price_list = create_price_list(variant)
    
    print("Creating users...")
    users = create_users(customers)
    
    print("Creating stock location...")
    location = create_stock_location()
    
    print("Creating BOM...")
    bom = create_bom(variant, raw_materials, packaging_materials, units)
    
    print("Creating opening stock...")
    create_opening_stock(location, raw_materials, packaging_materials, variant)
    
    print("\n✅ Benchmark seed data created successfully!")
    print("\nDemo Credentials:")
    print("  Owner:          owner / demo123")
    print("  Admin:          admin / demo123")
    print("  Supervisor:     supervisor / demo123")
    print("  Accountant:     accountant / demo123")
    print("  Salesman A:     salesman_a / demo123")
    print("  Salesman B:     salesman_b / demo123")
    print("\nBenchmark Data:")
    print("  Product:        Murukku 200g (MRK-200)")
    print("  Customers:      Retailer A (Tamil Nadu), Distributor B (Karnataka)")
    print("  Opening Stock:  Flour 100kg, Oil 30L, Spice 5kg, Pouches 500, Cartons 30, FG 50")
    print("  BOM:            200 packets/batch with standard quantities")
    print("  Selling Price:  ₹50/packet")


if __name__ == '__main__':
    main()