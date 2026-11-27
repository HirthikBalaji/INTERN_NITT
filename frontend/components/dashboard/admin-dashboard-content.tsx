'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatCurrency, formatDate } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Plus, Filter, Truck, AlertTriangle, Eye } from 'lucide-react'

type Paginated<T> = { results: T[]; count: number }

export function AdminDashboardContent() {
  const orders = useQuery({
    queryKey: ['dashboard', 'orders'],
    queryFn: () => api.getSalesOrders({ ordering: '-created_at', page_size: 8 }) as Promise<Paginated<any>>,
  })
  const invoices = useQuery({
    queryKey: ['dashboard', 'invoices'],
    queryFn: () => api.getInvoices({ ordering: '-created_at', page_size: 6 }) as Promise<Paginated<any>>,
  })
  const lowStock = useQuery({
    queryKey: ['dashboard', 'low-stock'],
    queryFn: () => api.getInventoryItems({ ordering: 'current_quantity' }) as Promise<Paginated<any>>,
  })

  const orderRows = orders.data?.results || []
  const invoiceRows = invoices.data?.results || []
  const stockRows = (lowStock.data?.results || []).filter((row: any) => Number(row.current_quantity) < 10).slice(0, 4)
  const pending = orderRows.filter((order: any) => order.status === 'SUBMITTED').length
  const toInvoice = orderRows.filter((order: any) => order.status === 'APPROVED').length
  const toDispatch = orderRows.filter((order: any) => order.status === 'INVOICED' || order.status === 'PARTIALLY_DISPATCHED').length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Factory Admin Dashboard</h1>
          <p className="text-muted-foreground mt-1">Manage orders, invoices, and dispatches</p>
        </div>
        <Button asChild>
          <a href="/dashboard/admin/orders/create"><Plus className="mr-2 h-4 w-4" />Create Order</a>
        </Button>
      </div>

      {orders.isError && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
          Unable to load live dashboard data. Check backend connectivity and try again.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <MetricCard title="Pending Approval" value={pending} icon={<Filter className="h-4 w-4 text-muted-foreground" />} />
        <MetricCard title="To Invoice" value={toInvoice} icon={<Filter className="h-4 w-4 text-muted-foreground" />} />
        <MetricCard title="To Dispatch" value={toDispatch} icon={<Truck className="h-4 w-4 text-muted-foreground" />} />
        <MetricCard title="Low Stock Items" value={stockRows.length} icon={<AlertTriangle className="h-4 w-4 text-muted-foreground" />} warning />
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent Orders</CardTitle>
          {orders.isLoading && <span className="text-sm text-muted-foreground">Loading…</span>}
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Order #</TableHead><TableHead>Customer</TableHead><TableHead>Date</TableHead>
                <TableHead>Status</TableHead><TableHead className="text-right">Total</TableHead><TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {orderRows.length === 0 && !orders.isLoading && (
                <TableRow><TableCell colSpan={6} className="text-center text-muted-foreground">No orders found.</TableCell></TableRow>
              )}
              {orderRows.map((order: any) => (
                <TableRow key={order.id}>
                  <TableCell className="font-medium">{order.order_number}</TableCell>
                  <TableCell>{order.customer_name}</TableCell>
                  <TableCell>{formatDate(order.order_date)}</TableCell>
                  <TableCell><StatusBadge status={order.status} /></TableCell>
                  <TableCell className="text-right font-medium">{formatCurrency(order.total_amount)}</TableCell>
                  <TableCell className="text-right">
                    <Button variant="ghost" size="icon" asChild>
                      <a href={`/dashboard/admin/orders/${order.id}`}><Eye className="h-4 w-4" /></a>
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Recent Invoices</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <TableHeader><TableRow><TableHead>Invoice #</TableHead><TableHead>Customer</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Amount</TableHead></TableRow></TableHeader>
              <TableBody>
                {invoiceRows.length === 0 && <TableRow><TableCell colSpan={4} className="text-center text-muted-foreground">No invoices found.</TableCell></TableRow>}
                {invoiceRows.map((invoice: any) => (
                  <TableRow key={invoice.id}>
                    <TableCell className="font-medium">{invoice.invoice_number}</TableCell>
                    <TableCell>{invoice.customer_name}</TableCell>
                    <TableCell><StatusBadge status={invoice.status} /></TableCell>
                    <TableCell className="text-right font-medium">{formatCurrency(invoice.total_amount)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Stock Alerts</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {stockRows.length === 0 && <p className="text-sm text-muted-foreground">No low-stock balances found.</p>}
            {stockRows.map((item: any) => (
              <div key={item.id} className="flex items-center justify-between rounded-lg border p-3">
                <div>
                  <p className="font-medium">{item.item_name}</p>
                  <p className="text-sm text-muted-foreground">Current: {item.current_quantity} {item.unit_code}</p>
                </div>
                <Button variant="outline" size="sm" asChild><a href="/dashboard/admin/purchase-orders/create">Create PO</a></Button>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

function MetricCard({ title, value, icon, warning = false }: { title: string; value: number; icon: React.ReactNode; warning?: boolean }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>{icon}
      </CardHeader>
      <CardContent><div className={`text-2xl font-bold ${warning ? 'text-orange-600' : ''}`}>{value}</div></CardContent>
    </Card>
  )
}

function StatusBadge({ status }: { status: string }) {
  const color = status === 'APPROVED' || status === 'POSTED' || status === 'DISPATCHED'
    ? 'bg-green-100 text-green-800'
    : status === 'SUBMITTED' ? 'bg-blue-100 text-blue-800'
    : status === 'INVOICED' || status === 'PARTIALLY_DISPATCHED' ? 'bg-purple-100 text-purple-800'
    : status === 'CANCELLED' || status === 'REJECTED' ? 'bg-red-100 text-red-800'
    : 'bg-gray-100 text-gray-800'
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${color}`}>{status}</span>
}
