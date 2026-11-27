'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatDate, formatNumber } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Plus, AlertTriangle, TrendingUp, Package, Factory } from 'lucide-react'

type Paginated<T> = { results: T[]; count: number }

export function ProductionDashboardContent() {
  const runs = useQuery({
    queryKey: ['dashboard', 'production-runs'],
    queryFn: () => api.getProductionRuns({ ordering: '-planned_date', page_size: 10 }) as Promise<Paginated<any>>,
  })
  const stock = useQuery({
    queryKey: ['dashboard', 'production-stock'],
    queryFn: () => api.getInventoryItems({ ordering: 'current_quantity' }) as Promise<Paginated<any>>,
  })

  const rows = runs.data?.results || []
  const totalOutput = rows.reduce((sum: number, run: any) => sum + Number(run.good_output_quantity || 0), 0)
  const plannedOutput = rows.reduce((sum: number, run: any) => sum + Number(run.planned_quantity || 0), 0)
  const flagged = rows.filter((run: any) => run.yield_variance_flagged).length
  const lowStock = (stock.data?.results || []).filter((row: any) => Number(row.current_quantity) < 10)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Production Dashboard</h1>
          <p className="text-muted-foreground mt-1">Monitor production runs, variances, and costs</p>
        </div>
        <Button asChild><a href="/dashboard/production/runs/create"><Plus className="mr-2 h-4 w-4" />New Production Run</a></Button>
      </div>

      {runs.isError && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
          Unable to load live production data.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Metric title="Runs Shown" value={String(rows.length)} icon={<Factory className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Good Output" value={formatNumber(totalOutput)} icon={<Package className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Planned Output" value={formatNumber(plannedOutput)} icon={<TrendingUp className="h-4 w-4 text-muted-foreground" />} />
        <Metric title="Flagged Variances" value={String(flagged)} icon={<AlertTriangle className="h-4 w-4 text-muted-foreground" />} warning />
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Production Runs</CardTitle>{runs.isLoading && <span className="text-sm text-muted-foreground">Loading…</span>}
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>Run #</TableHead><TableHead>Product</TableHead><TableHead>Date</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Planned</TableHead><TableHead className="text-right">Actual</TableHead><TableHead className="text-right">Cost/Packet</TableHead></TableRow></TableHeader>
            <TableBody>
              {rows.length === 0 && !runs.isLoading && <TableRow><TableCell colSpan={7} className="text-center text-muted-foreground">No production runs found.</TableCell></TableRow>}
              {rows.map((run: any) => (
                <TableRow key={run.id}>
                  <TableCell className="font-medium">{run.run_number}</TableCell>
                  <TableCell>{run.product_variant_name}</TableCell>
                  <TableCell>{formatDate(run.planned_date)}</TableCell>
                  <TableCell>{run.status}</TableCell>
                  <TableCell className="text-right">{formatNumber(run.planned_quantity)}</TableCell>
                  <TableCell className="text-right">{formatNumber(run.good_output_quantity)}</TableCell>
                  <TableCell className="text-right">{run.cost_per_packet ? `₹${run.cost_per_packet}` : '—'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Low Stock Alerts</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {lowStock.length === 0 && <p className="text-sm text-muted-foreground">No low-stock balances found.</p>}
          {lowStock.map((item: any) => (
            <div key={item.id} className="flex items-center justify-between rounded-lg border p-3">
              <span className="font-medium">{item.item_name}</span>
              <span className="text-sm text-orange-700">{item.current_quantity} {item.unit_code}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  )
}

function Metric({ title, value, icon, warning = false }: { title: string; value: string; icon: React.ReactNode; warning?: boolean }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2"><CardTitle className="text-sm font-medium">{title}</CardTitle>{icon}</CardHeader>
      <CardContent><div className={`text-2xl font-bold ${warning ? 'text-orange-600' : ''}`}>{value}</div></CardContent>
    </Card>
  )
}
