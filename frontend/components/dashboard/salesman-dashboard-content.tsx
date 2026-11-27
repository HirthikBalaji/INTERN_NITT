'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatCurrency, formatDate } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Plus, ShoppingCart, Package, IndianRupee } from 'lucide-react'

type Paginated<T> = { results: T[]; count: number }

export function SalesmanDashboardContent() {
  const orders = useQuery({
    queryKey: ['dashboard', 'my-orders'],
    queryFn: () => api.getSalesOrders({ ordering: '-created_at', page_size: 10 }) as Promise<Paginated<any>>,
  })
  const customers = useQuery({
    queryKey: ['dashboard', 'my-customers'],
    queryFn: () => api.getCustomers({ ordering: 'code', page_size: 20 }) as Promise<Paginated<any>>,
  })

  const rows = orders.data?.results || []
  const totalValue = rows.reduce((sum: number, order: any) => sum + Number(order.total_amount || 0), 0)
  const draft = rows.filter((order: any) => order.status === 'DRAFT').length
  const submitted = rows.filter((order: any) => order.status === 'SUBMITTED').length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Salesman Dashboard</h1>
          <p className="text-muted-foreground mt-1">Your assigned customers and orders</p>
        </div>
        <Button asChild><a href="/dashboard/salesman/orders/create"><Plus className="mr-2 h-4 w-4" />New Order</a></Button>
      </div>

      {orders.isError && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
          Unable to load live order data.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Metric title="My Orders" value={String(rows.length)} icon={<ShoppingCart className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Draft" value={String(draft)} icon={<ShoppingCart className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Awaiting Approval" value={String(submitted)} icon={<Package className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Order Value" value={formatCurrency(totalValue)} icon={<IndianRupee className="h-4 w-4 text-muted-foreground" />} />
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between"><CardTitle>My Orders</CardTitle>{orders.isLoading && <span className="text-sm text-muted-foreground">Loading…</span>}</CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>Order #</TableHead><TableHead>Customer</TableHead><TableHead>Date</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Total</TableHead></TableRow></TableHeader>
            <TableBody>
              {rows.length === 0 && !orders.isLoading && <TableRow><TableCell colSpan={5} className="text-center text-muted-foreground">No orders found.</TableCell></TableRow>}
              {rows.map((order: any) => (
                <TableRow key={order.id}>
                  <TableCell className="font-medium">{order.order_number}</TableCell>
                  <TableCell>{order.customer_name}</TableCell>
                  <TableCell>{formatDate(order.order_date)}</TableCell>
                  <TableCell>{order.status}</TableCell>
                  <TableCell className="text-right font-medium">{formatCurrency(order.total_amount)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Assigned Customers</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>Code</TableHead><TableHead>Name</TableHead><TableHead>City</TableHead><TableHead>State</TableHead></TableRow></TableHeader>
            <TableBody>
              {(customers.data?.results || []).length === 0 && <TableRow><TableCell colSpan={4} className="text-center text-muted-foreground">No assigned customers found.</TableCell></TableRow>}
              {(customers.data?.results || []).map((customer: any) => (
                <TableRow key={customer.id}><TableCell className="font-medium">{customer.code}</TableCell><TableCell>{customer.name}</TableCell><TableCell>{customer.city}</TableCell><TableCell>{customer.state}</TableCell></TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}

function Metric({ title, value, icon }: { title: string; value: string; icon: React.ReactNode }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2"><CardTitle className="text-sm font-medium">{title}</CardTitle>{icon}</CardHeader>
      <CardContent><div className="text-2xl font-bold">{value}</div></CardContent>
    </Card>
  )
}
