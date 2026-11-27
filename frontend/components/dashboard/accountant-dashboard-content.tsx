'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatCurrency, formatDate } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { FileText, Receipt, Wallet, ClipboardCheck } from 'lucide-react'

type Paginated<T> = { results: T[]; count: number }

export function AccountantDashboardContent() {
  const receivables = useQuery({
    queryKey: ['dashboard', 'receivables'],
    queryFn: () => api.getReceivables({ ordering: '-total_outstanding', page_size: 8 }) as Promise<Paginated<any>>,
  })
  const invoices = useQuery({
    queryKey: ['dashboard', 'accountant-invoices'],
    queryFn: () => api.getInvoices({ ordering: '-created_at', page_size: 8 }) as Promise<Paginated<any>>,
  })
  const payments = useQuery({
    queryKey: ['dashboard', 'payments'],
    queryFn: () => api.getPayments({ ordering: '-payment_date', page_size: 8 }) as Promise<Paginated<any>>,
  })
  const events = useQuery({
    queryKey: ['dashboard', 'audit-events'],
    queryFn: () => api.getBusinessEvents({ ordering: '-timestamp', page_size: 8 }) as Promise<Paginated<any>>,
  })

  const receivableRows = receivables.data?.results || []
  const invoiceRows = invoices.data?.results || []
  const paymentRows = payments.data?.results || []
  const eventRows = events.data?.results || []
  const outstanding = receivableRows.reduce((sum: number, row: any) => sum + Number(row.total_outstanding || 0), 0)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Accountant Dashboard</h1>
        <p className="text-muted-foreground mt-1">Read-only financial, GST, and audit visibility</p>
      </div>

      {(receivables.isError || invoices.isError || payments.isError) && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
          Unable to load live accounting data.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Metric title="Outstanding" value={formatCurrency(outstanding)} icon={<Wallet className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Invoices Shown" value={String(invoiceRows.length)} icon={<Receipt className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Payments Shown" value={String(paymentRows.length)} icon={<FileText className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Audit Events" value={String(eventRows.length)} icon={<ClipboardCheck className="h-4 w-4 text-muted-foreground" />} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Customer Receivables</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <TableHeader><TableRow><TableHead>Customer</TableHead><TableHead className="text-right">Outstanding</TableHead></TableRow></TableHeader>
              <TableBody>
                {receivableRows.length === 0 && <TableRow><TableCell colSpan={2} className="text-center text-muted-foreground">No receivables found.</TableCell></TableRow>}
                {receivableRows.map((row: any) => (
                  <TableRow key={row.id}><TableCell>{row.customer?.name || row.customer_name}</TableCell><TableCell className="text-right font-medium">{formatCurrency(row.total_outstanding)}</TableCell></TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Recent Payments</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <TableHeader><TableRow><TableHead>Payment #</TableHead><TableHead>Date</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Amount</TableHead></TableRow></TableHeader>
              <TableBody>
                {paymentRows.length === 0 && <TableRow><TableCell colSpan={4} className="text-center text-muted-foreground">No payments found.</TableCell></TableRow>}
                {paymentRows.map((row: any) => (
                  <TableRow key={row.id}>
                    <TableCell className="font-medium">{row.payment_number}</TableCell>
                    <TableCell>{formatDate(row.payment_date)}</TableCell>
                    <TableCell>{row.status}</TableCell>
                    <TableCell className="text-right font-medium">{formatCurrency(row.amount)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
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
