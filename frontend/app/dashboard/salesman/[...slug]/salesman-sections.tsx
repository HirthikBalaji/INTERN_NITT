'use client'

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  Plus,
  ShoppingCart,
  Users,
  Package,
  ClipboardList,
  BarChart3,
  CheckCircle2,
} from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

export default function SalesmanSections({ slug }: { slug: string[] }) {
  const section = slug[0] || 'orders'
  const [booked, setBooked] = useState(false)

  const renderContent = () => {
    // 1. Create order
    if (section === 'create-order' || (section === 'orders' && slug[1] === 'create')) {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Book Sales Order</h1>
            <p className="text-muted-foreground mt-1">Take order on field and submit directly to factory</p>
          </div>

          {booked ? (
            <Card className="border-green-200 bg-green-50">
              <CardContent className="pt-6 flex items-center gap-4 text-green-800">
                <CheckCircle2 className="h-6 w-6 text-green-600" />
                <div>
                  <h3 className="font-semibold">Order Booked Successfully!</h3>
                  <p className="text-sm">Order SO-000005 has been submitted for factory approval.</p>
                </div>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>Order Entry Form</CardTitle>
                <CardDescription>Select customer and items</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Customer</label>
                    <Input defaultValue="Retailer A (Chennai)" />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Delivery Date</label>
                    <Input type="date" defaultValue={new Date().toISOString().split('T')[0]} />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Product Item</label>
                    <Input defaultValue="Murukku 200g (MRK-200)" />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Quantity</label>
                    <Input type="number" defaultValue="50" />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Price per Packet</label>
                    <Input defaultValue="₹50.00" disabled />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Total Amount</label>
                    <Input defaultValue="₹2,500.00" disabled />
                  </div>
                </div>
                <div className="flex justify-end gap-3 pt-4">
                  <Button variant="outline" asChild>
                    <Link href="/dashboard/salesman/orders">Cancel</Link>
                  </Button>
                  <Button onClick={() => setBooked(true)}>Submit Order</Button>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )
    }

    // 2. Customers
    if (section === 'customers') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">My Assigned Customers</h1>
              <p className="text-muted-foreground mt-1">Retailers and distributors in your territory</p>
            </div>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Customer Contacts</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Code</TableHead>
                    <TableHead>Customer Name</TableHead>
                    <TableHead>City</TableHead>
                    <TableHead>Phone</TableHead>
                    <TableHead className="text-right">Outstanding</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { code: 'RET-A', name: 'Retailer A', city: 'Chennai', phone: '9876543210', bal: '3875.00' },
                    { code: 'RET-B', name: 'Retailer B', city: 'Coimbatore', phone: '9876543211', bal: '0.00' },
                  ].map((c) => (
                    <TableRow key={c.code}>
                      <TableCell className="font-mono text-xs">{c.code}</TableCell>
                      <TableCell className="font-medium">{c.name}</TableCell>
                      <TableCell>{c.city}</TableCell>
                      <TableCell>{c.phone}</TableCell>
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

    // 3. Products
    if (section === 'products') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Product Catalogue</h1>
            <p className="text-muted-foreground mt-1">Available products, warehouse stock, and pricing</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Products in Price List</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Code</TableHead>
                    <TableHead>Product Name</TableHead>
                    <TableHead className="text-right">Price</TableHead>
                    <TableHead>Unit</TableHead>
                    <TableHead className="text-right">Stock Available</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { code: 'MRK-200', name: 'Murukku 200g', price: '50.00', unit: 'pkt', stock: 88 },
                    { code: 'MIX-150', name: 'Mixture 150g', price: '45.00', unit: 'pkt', stock: 150 },
                    { code: 'CHP-100', name: 'Chips 100g', price: '35.00', unit: 'pkt', stock: 200 },
                    { code: 'SWT-250', name: 'Sweets 250g', price: '80.00', unit: 'pkt', stock: 50 },
                  ].map((p) => (
                    <TableRow key={p.code}>
                      <TableCell className="font-mono text-xs">{p.code}</TableCell>
                      <TableCell className="font-medium">{p.name}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(p.price)}</TableCell>
                      <TableCell>{p.unit}</TableCell>
                      <TableCell className="text-right">{p.stock} pkts</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 4. Orders
    if (section === 'orders') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">My Orders</h1>
              <p className="text-muted-foreground mt-1">Track status of submitted orders</p>
            </div>
            <Button asChild>
              <Link href="/dashboard/salesman/create-order">
                <Plus className="mr-2 h-4 w-4" /> Book New Order
              </Link>
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Order History</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Order #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Total</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { no: 'SO-000001', cust: 'Retailer A', date: '2024-01-15', status: 'DISPATCHED', total: '7875.00' },
                    { no: 'SO-000002', cust: 'Retailer B', date: '2024-01-16', status: 'APPROVED', total: '4725.00' },
                    { no: 'SO-000003', cust: 'Retailer A', date: '2024-01-17', status: 'SUBMITTED', total: '3150.00' },
                  ].map((o) => (
                    <TableRow key={o.no}>
                      <TableCell className="font-medium">{o.no}</TableCell>
                      <TableCell>{o.cust}</TableCell>
                      <TableCell>{formatDate(o.date)}</TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          o.status === 'DISPATCHED' ? 'bg-purple-100 text-purple-800' :
                          o.status === 'APPROVED' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'
                        }`}>
                          {o.status}
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(o.total)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 5. Sales history
    if (section === 'history') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Sales History &amp; Targets</h1>
            <p className="text-muted-foreground mt-1">Monthly performance and commission calculations</p>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>MTD Target Progress</CardTitle>
                <CardDescription>Target: ₹50,000 | Achieved: ₹42,500 (85%)</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="w-full bg-slate-100 h-4 rounded-full overflow-hidden">
                  <div className="bg-green-600 h-full w-[85%] rounded-full" />
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Commission Earned</CardTitle>
                <CardDescription>Calculated based on cleared collections</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">₹2,125.00</div>
              </CardContent>
            </Card>
          </div>
        </div>
      )
    }

    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight capitalize">{section.replace(/-/g, ' ')}</h1>
          <p className="text-muted-foreground mt-1">Sales view: /dashboard/salesman/{slug.join('/')}</p>
        </div>
      </div>
    )
  }

  return <>{renderContent()}</>
}
