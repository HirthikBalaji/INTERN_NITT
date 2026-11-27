'use client'

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  Plus,
  Search,
  Filter,
  Eye,
  Edit,
  Truck,
  ArrowLeft,
  FileText,
  CreditCard,
  Users,
  Package,
  BarChart3,
  Settings,
  ShoppingCart,
  CheckCircle2,
} from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

export default function AdminSections({ slug }: { slug: string[] }) {
  const section = slug[0] || 'overview'
  const subAction = slug[1]
  const [submitted, setSubmitted] = useState(false)

  const renderContent = () => {
    // 1. Orders section
    if (section === 'orders') {
      if (subAction === 'create') {
        return (
          <div className="space-y-6">
            <div className="flex items-center gap-4">
              <Button variant="outline" size="sm" asChild>
                <Link href="/dashboard/admin/orders">
                  <ArrowLeft className="mr-2 h-4 w-4" /> Back to Orders
                </Link>
              </Button>
              <div>
                <h1 className="text-2xl font-bold">Create New Sales Order</h1>
                <p className="text-muted-foreground text-sm">Enter order details for approval</p>
              </div>
            </div>

            {submitted ? (
              <Card className="border-green-200 bg-green-50">
                <CardContent className="pt-6 flex items-center gap-4 text-green-800">
                  <CheckCircle2 className="h-6 w-6 text-green-600" />
                  <div>
                    <h3 className="font-semibold">Order Created Successfully</h3>
                    <p className="text-sm">The order has been created and submitted for review.</p>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardHeader>
                  <CardTitle>Order Form</CardTitle>
                  <CardDescription>Fill in customer and product line items</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Customer</label>
                      <Input placeholder="Select or type customer name (e.g. Retailer A)" defaultValue="Retailer A" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Order Date</label>
                      <Input type="date" defaultValue={new Date().toISOString().split('T')[0]} />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Product Item</label>
                      <Input placeholder="e.g. Murukku 200g" defaultValue="Murukku 200g" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Quantity (packets)</label>
                      <Input type="number" defaultValue="150" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Unit Price (₹)</label>
                      <Input type="number" defaultValue="50.00" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">GST Rate</label>
                      <Input defaultValue="5% (GST)" disabled />
                    </div>
                  </div>
                  <div className="flex justify-end gap-3 pt-4">
                    <Button variant="outline" asChild>
                      <Link href="/dashboard/admin/orders">Cancel</Link>
                    </Button>
                    <Button onClick={() => setSubmitted(true)}>Submit Order</Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )
      }

      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Sales Orders Management</h1>
              <p className="text-muted-foreground mt-1">Review, approve, and track all customer orders</p>
            </div>
            <Button asChild>
              <Link href="/dashboard/admin/orders/create">
                <Plus className="mr-2 h-4 w-4" /> Create Order
              </Link>
            </Button>
          </div>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>All Orders</CardTitle>
              <div className="flex gap-2">
                <Button variant="outline" size="sm">
                  <Search className="mr-2 h-4 w-4" /> Search
                </Button>
                <Button variant="outline" size="sm">
                  <Filter className="mr-2 h-4 w-4" /> Filter
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Order #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Salesman</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Total</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { id: 1, no: 'SO-000001', cust: 'Retailer A', rep: 'Salesman A', date: '2024-01-15', status: 'APPROVED', total: '7875.00' },
                    { id: 2, no: 'SO-000002', cust: 'Distributor B', rep: 'Salesman B', date: '2024-01-16', status: 'SUBMITTED', total: '6300.00' },
                    { id: 3, no: 'SO-000003', cust: 'Wholesale C', rep: 'Salesman A', date: '2024-01-17', status: 'DRAFT', total: '15000.00' },
                    { id: 4, no: 'SO-000004', cust: 'Supermarket D', rep: 'Salesman B', date: '2024-01-18', status: 'INVOICED', total: '23625.00' },
                  ].map((order) => (
                    <TableRow key={order.id}>
                      <TableCell className="font-medium">{order.no}</TableCell>
                      <TableCell>{order.cust}</TableCell>
                      <TableCell>{order.rep}</TableCell>
                      <TableCell>{formatDate(order.date)}</TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          order.status === 'APPROVED' ? 'bg-green-100 text-green-800' :
                          order.status === 'SUBMITTED' ? 'bg-blue-100 text-blue-800' :
                          order.status === 'INVOICED' ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-800'
                        }`}>
                          {order.status}
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(order.total)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button variant="ghost" size="icon" asChild>
                            <Link href={`/dashboard/admin/orders/${order.id}`}><Eye className="h-4 w-4" /></Link>
                          </Button>
                          <Button variant="ghost" size="icon" asChild>
                            <Link href={`/dashboard/admin/orders/${order.id}/approve`}><Edit className="h-4 w-4" /></Link>
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 2. Invoices section
    if (section === 'invoices') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Tax Invoices</h1>
              <p className="text-muted-foreground mt-1">Generate and post GST compliant tax invoices</p>
            </div>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Invoices Register</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Invoice #</TableHead>
                    <TableHead>Order #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Taxable</TableHead>
                    <TableHead>GST</TableHead>
                    <TableHead className="text-right">Grand Total</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { inv: 'INV-2024-25-000001', so: 'SO-000001', cust: 'Retailer A', date: '2024-01-15', tax: '7500.00', gst: '375.00', total: '7875.00', status: 'POSTED' },
                    { inv: 'INV-2024-25-000002', so: 'SO-000004', cust: 'Supermarket D', date: '2024-01-18', tax: '22500.00', gst: '1125.00', total: '23625.00', status: 'POSTED' },
                    { inv: 'INV-2024-25-000003', so: 'SO-000002', cust: 'Distributor B', date: '2024-01-19', tax: '6000.00', gst: '300.00', total: '6300.00', status: 'DRAFT' },
                  ].map((inv, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{inv.inv}</TableCell>
                      <TableCell>{inv.so}</TableCell>
                      <TableCell>{inv.cust}</TableCell>
                      <TableCell>{formatDate(inv.date)}</TableCell>
                      <TableCell>{formatCurrency(inv.tax)}</TableCell>
                      <TableCell>{formatCurrency(inv.gst)}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(inv.total)}</TableCell>
                      <TableCell>
                        <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium bg-green-100 text-green-800">
                          {inv.status}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 3. Dispatches section
    if (section === 'dispatches') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Dispatches & Shipments</h1>
              <p className="text-muted-foreground mt-1">Manage delivery notes and shipment tracking</p>
            </div>
            <Button asChild>
              <Link href="/dashboard/admin/dispatches/create">
                <Truck className="mr-2 h-4 w-4" /> Create Dispatch
              </Link>
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Recent Dispatches</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Dispatch #</TableHead>
                    <TableHead>Invoice #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Vehicle #</TableHead>
                    <TableHead>Driver</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { no: 'DSP-000001', inv: 'INV-2024-25-000001', cust: 'Retailer A', vehicle: 'TN-01-AB-1234', driver: 'Kannan', status: 'DELIVERED' },
                    { no: 'DSP-000002', inv: 'INV-2024-25-000002', cust: 'Supermarket D', vehicle: 'TN-09-CD-5678', driver: 'Murugan', status: 'IN_TRANSIT' },
                  ].map((dsp, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{dsp.no}</TableCell>
                      <TableCell>{dsp.inv}</TableCell>
                      <TableCell>{dsp.cust}</TableCell>
                      <TableCell>{dsp.vehicle}</TableCell>
                      <TableCell>{dsp.driver}</TableCell>
                      <TableCell>
                        <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium bg-blue-100 text-blue-800">
                          {dsp.status}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 4. Payments section
    if (section === 'payments') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Customer Payments</h1>
            <p className="text-muted-foreground mt-1">Track collections, bank deposits, and receipts</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Received Payments</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Receipt #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Mode</TableHead>
                    <TableHead className="text-right">Amount</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { no: 'REC-001', cust: 'Retailer A', date: '2024-01-20', mode: 'BANK_TRANSFER', amount: '4000.00', status: 'CLEARED' },
                    { no: 'REC-002', cust: 'Wholesale C', date: '2024-01-21', mode: 'CHEQUE', amount: '10000.00', status: 'CLEARED' },
                    { no: 'REC-003', cust: 'Supermarket D', date: '2024-01-22', mode: 'UPI', amount: '5000.00', status: 'CLEARED' },
                  ].map((p, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{p.no}</TableCell>
                      <TableCell>{p.cust}</TableCell>
                      <TableCell>{formatDate(p.date)}</TableCell>
                      <TableCell>{p.mode}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(p.amount)}</TableCell>
                      <TableCell>
                        <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium bg-green-100 text-green-800">
                          {p.status}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 5. Customers section
    if (section === 'customers') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Customers Directory</h1>
              <p className="text-muted-foreground mt-1">Manage retail & wholesale clients and credit limits</p>
            </div>
            <Button>
              <Plus className="mr-2 h-4 w-4" /> Add Customer
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Customer Accounts</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Code</TableHead>
                    <TableHead>Name</TableHead>
                    <TableHead>City</TableHead>
                    <TableHead>GSTIN</TableHead>
                    <TableHead className="text-right">Credit Limit</TableHead>
                    <TableHead className="text-right">Balance</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { code: 'RET-A', name: 'Retailer A', city: 'Chennai', gstin: '33AAAAA0000A1Z5', credit: '50000.00', bal: '3875.00' },
                    { code: 'DST-B', name: 'Distributor B', city: 'Bengaluru', gstin: '29BBBBB1111B2Z6', credit: '100000.00', bal: '6300.00' },
                    { code: 'WHL-C', name: 'Wholesale C', city: 'Coimbatore', gstin: '33CCCCC2222C3Z7', credit: '75000.00', bal: '5750.00' },
                    { code: 'SPM-D', name: 'Supermarket D', city: 'Madurai', gstin: '33DDDDD3333D4Z8', credit: '150000.00', bal: '18625.00' },
                  ].map((c) => (
                    <TableRow key={c.code}>
                      <TableCell className="font-medium">{c.code}</TableCell>
                      <TableCell>{c.name}</TableCell>
                      <TableCell>{c.city}</TableCell>
                      <TableCell className="font-mono text-xs">{c.gstin}</TableCell>
                      <TableCell className="text-right">{formatCurrency(c.credit)}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(c.bal)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 6. Prices section
    if (section === 'prices') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Price Lists Master</h1>
              <p className="text-muted-foreground mt-1">Product variant pricing and tier structures</p>
            </div>
            <Button>
              <Plus className="mr-2 h-4 w-4" /> New Price Rule
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Current Price List (Standard 2024)</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>SKU</TableHead>
                    <TableHead>Product Name</TableHead>
                    <TableHead>Unit</TableHead>
                    <TableHead className="text-right">Base Price</TableHead>
                    <TableHead>GST %</TableHead>
                    <TableHead className="text-right">MRP</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { sku: 'MRK-200', name: 'Murukku 200g', unit: 'pkt', price: '47.62', gst: '5%', mrp: '50.00' },
                    { sku: 'MIX-150', name: 'Mixture 150g', unit: 'pkt', price: '42.86', gst: '5%', mrp: '45.00' },
                    { sku: 'CHP-100', name: 'Chips 100g', unit: 'pkt', price: '33.33', gst: '5%', mrp: '35.00' },
                    { sku: 'SWT-250', name: 'Sweets 250g', unit: 'pkt', price: '76.19', gst: '5%', mrp: '80.00' },
                  ].map((p) => (
                    <TableRow key={p.sku}>
                      <TableCell className="font-mono text-xs">{p.sku}</TableCell>
                      <TableCell className="font-medium">{p.name}</TableCell>
                      <TableCell>{p.unit}</TableCell>
                      <TableCell className="text-right">{formatCurrency(p.price)}</TableCell>
                      <TableCell>{p.gst}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(p.mrp)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 7. Reports section
    if (section === 'reports') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Factory Reports Hub</h1>
            <p className="text-muted-foreground mt-1">Operational, financial, and compliance exports</p>
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[
              { title: 'GSTR-1 Outward', desc: 'Outward supplies for monthly GST return', href: '/reports/generate?type=GST_OUTWARD' },
              { title: 'GSTR-3B Summary', desc: 'Monthly self-assessment return summary', href: '/reports/generate?type=GST3B' },
              { title: 'Sales Register', desc: 'Detailed invoice-level sales chronicle', href: '/reports/generate?type=SALES_REGISTER' },
              { title: 'Collections Report', desc: 'Customer payments and settlements log', href: '/reports/generate?type=PAYMENTS_COLLECTIONS' },
            ].map((rep, idx) => (
              <Card key={idx} className="hover:shadow-md transition-shadow">
                <CardHeader>
                  <CardTitle className="text-lg">{rep.title}</CardTitle>
                  <CardDescription>{rep.desc}</CardDescription>
                </CardHeader>
                <CardContent>
                  <Button variant="outline" className="w-full" asChild>
                    <Link href={rep.href}>
                      <FileText className="mr-2 h-4 w-4" /> View &amp; Export
                    </Link>
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )
    }

    // 8. Settings section
    if (section === 'settings') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Admin Settings</h1>
            <p className="text-muted-foreground mt-1">Factory parameters and general configurations</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Factory Profile</CardTitle>
              <CardDescription>Company information used on tax invoices and dispatch slips</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Factory Name</label>
                  <Input defaultValue="NITT Snack Foods Manufacturing Unit" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">GSTIN</label>
                  <Input defaultValue="33AABCN1234F1Z9" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Default State</label>
                  <Input defaultValue="Tamil Nadu (Code: 33)" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Tolerance Threshold</label>
                  <Input defaultValue="3.0%" />
                </div>
              </div>
              <Button onClick={() => alert('Settings saved successfully!')}>Save Changes</Button>
            </CardContent>
          </Card>
        </div>
      )
    }

    // Default catch-all
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight capitalize">{section.replace(/-/g, ' ')}</h1>
          <p className="text-muted-foreground mt-1">Admin section overview</p>
        </div>
        <Card>
          <CardHeader>
            <CardTitle className="capitalize">{section.replace(/-/g, ' ')} Details</CardTitle>
            <CardDescription>Viewing path: /dashboard/admin/{slug.join('/')}</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">This section is ready and active.</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return <>{renderContent()}</>
}
