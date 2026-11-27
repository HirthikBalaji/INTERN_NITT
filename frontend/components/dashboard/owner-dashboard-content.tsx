'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatCurrency, formatNumber } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { IndianRupee, ShoppingCart, Package, Factory, TrendingUp } from 'lucide-react'

type Paginated<T> = { results: T[]; count: number }

export function OwnerDashboardContent() {
  const orders = useQuery({ queryKey: ['dashboard', 'owner-orders'], queryFn: () => api.getSalesOrders({ page_size: 100 }) as Promise<Paginated<any>> })
  const invoices = useQuery({ queryKey: ['dashboard', 'owner-invoices'], queryFn: () => api.getInvoices({ page_size: 100 }) as Promise<Paginated<any>> })
  const stock = useQuery({ queryKey: ['dashboard', 'owner-stock'], queryFn: () => api.getInventoryItems({ page_size: 100 }) as Promise<Paginated<any>> })
  const runs = useQuery({ queryKey: ['dashboard', 'owner-runs'], queryFn: () => api.getProductionRuns({ page_size: 100 }) as Promise<Paginated<any>> })
  const receivables = useQuery({ queryKey: ['dashboard', 'owner-receivables'], queryFn: () => api.getReceivables({ page_size: 100 }) as Promise<Paginated<any>> })

  const orderRows = orders.data?.results || []
  const invoiceRows = invoices.data?.results || []
  const stockRows = stock.data?.results || []
  const runRows = runs.data?.results || []
  const receivableRows = receivables.data?.results || []
  const sales = invoiceRows.filter((row: any) => row.status === 'POSTED').reduce((sum: number, row: any) => sum + Number(row.total_amount || 0), 0)
  const outstanding = receivableRows.reduce((sum: number, row: any) => sum + Number(row.total_outstanding || 0), 0)
  const output = runRows.reduce((sum: number, row: any) => sum + Number(row.good_output_quantity || 0), 0)
  const stockValue = stockRows.reduce((sum: number, row: any) => sum + Number(row.current_value || 0), 0)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Owner Dashboard</h1>
        <p className="text-muted-foreground mt-1">Business-wide performance and risk indicators</p>
      </div>

      {(orders.isError || invoices.isError || stock.isError) && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">Unable to load live business data.</div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        <Metric title="Posted Sales" value={formatCurrency(sales)} icon={<IndianRupee className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Outstanding" value={formatCurrency(outstanding)} icon={<TrendingUp className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Stock Value" value={formatCurrency(stockValue)} icon={<Package className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Orders" value={String(orderRows.length)} icon={<ShoppingCart className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Production Output" value={formatNumber(output)} icon={<Factory className="h-4 w-4 text-muted-foreground" />} />
      </div>

      <Card>
        <CardHeader><CardTitle>Recent Invoices</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>Invoice #</TableHead><TableHead>Customer</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Amount</TableHead></TableRow></TableHeader>
            <TableBody>
              {invoiceRows.length === 0 && <TableRow><TableCell colSpan={4} className="text-center text-muted-foreground">No invoices found.</TableCell></TableRow>}
              {invoiceRows.slice(0, 10).map((invoice: any) => (
                <TableRow key={invoice.id}>
                  <TableCell className="font-medium">{invoice.invoice_number}</TableCell>
                  <TableCell>{invoice.customer_name}</TableCell>
                  <TableCell>{invoice.status}</TableCell>
                  <TableCell className="text-right font-medium">{formatCurrency(invoice.total_amount)}</TableCell>
                </TableRow>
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
