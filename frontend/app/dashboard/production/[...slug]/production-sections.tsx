'use client'

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  Plus,
  Factory,
  Package,
  ClipboardList,
  AlertTriangle,
  CreditCard,
  BarChart3,
  ArrowLeft,
  CheckCircle2,
} from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

export default function ProductionSections({ slug }: { slug: string[] }) {
  const section = slug[0] || 'runs'
  const subAction = slug[1]
  const [created, setCreated] = useState(false)

  const renderContent = () => {
    // 1. Runs
    if (section === 'runs') {
      if (subAction === 'create') {
        return (
          <div className="space-y-6">
            <div className="flex items-center gap-4">
              <Button variant="outline" size="sm" asChild>
                <Link href="/dashboard/production/runs">
                  <ArrowLeft className="mr-2 h-4 w-4" /> Back to Runs
                </Link>
              </Button>
              <div>
                <h1 className="text-2xl font-bold">Start New Production Run</h1>
                <p className="text-muted-foreground text-sm">Issue batch and assign BOM recipe</p>
              </div>
            </div>

            {created ? (
              <Card className="border-green-200 bg-green-50">
                <CardContent className="pt-6 flex items-center gap-4 text-green-800">
                  <CheckCircle2 className="h-6 w-6 text-green-600" />
                  <div>
                    <h3 className="font-semibold">Production Run Started</h3>
                    <p className="text-sm">Batch PRN-000005 has been registered and materials are ready for issue.</p>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardHeader>
                  <CardTitle>Batch Parameters</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Product Variant</label>
                      <Input defaultValue="Murukku 200g (MRK-200)" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Planned Output (Packets)</label>
                      <Input type="number" defaultValue="250" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Select BOM Recipe</label>
                      <Input defaultValue="BOM-MRK-200-V1 (Default)" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Production Date</label>
                      <Input type="date" defaultValue={new Date().toISOString().split('T')[0]} />
                    </div>
                  </div>
                  <div className="flex justify-end gap-3 pt-4">
                    <Button variant="outline" asChild>
                      <Link href="/dashboard/production/runs">Cancel</Link>
                    </Button>
                    <Button onClick={() => setCreated(true)}>Initialize Batch</Button>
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
              <h1 className="text-3xl font-bold tracking-tight">Production Runs</h1>
              <p className="text-muted-foreground mt-1">Manage scheduled, active, and completed batch runs</p>
            </div>
            <Button asChild>
              <Link href="/dashboard/production/runs/create">
                <Plus className="mr-2 h-4 w-4" /> New Production Run
              </Link>
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>All Batch Runs</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Run #</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead className="text-right">Planned</TableHead>
                    <TableHead className="text-right">Actual</TableHead>
                    <TableHead className="text-right">Yield %</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Cost/Pkt</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { id: 'PRN-000001', product: 'Murukku 200g', date: '2024-01-15', planned: 200, actual: 188, yield: 94.0, status: 'COMPLETED', cost: '31.14' },
                    { id: 'PRN-000002', product: 'Mixture 150g', date: '2024-01-16', planned: 300, actual: 295, yield: 98.3, status: 'COMPLETED', cost: '28.50' },
                    { id: 'PRN-000003', product: 'Chips 100g', date: '2024-01-17', planned: 500, actual: 485, yield: 97.0, status: 'IN_PROGRESS', cost: '-' },
                    { id: 'PRN-000004', product: 'Sweets 250g', date: '2024-01-18', planned: 100, actual: 0, yield: 0, status: 'PLANNED', cost: '-' },
                  ].map((r) => (
                    <TableRow key={r.id}>
                      <TableCell className="font-medium">{r.id}</TableCell>
                      <TableCell>{r.product}</TableCell>
                      <TableCell>{formatDate(r.date)}</TableCell>
                      <TableCell className="text-right">{r.planned}</TableCell>
                      <TableCell className="text-right">{r.actual || '-'}</TableCell>
                      <TableCell className="text-right font-medium">
                        {r.yield ? `${r.yield}%` : '-'}
                      </TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          r.status === 'COMPLETED' ? 'bg-green-100 text-green-800' :
                          r.status === 'IN_PROGRESS' ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'
                        }`}>
                          {r.status}
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-medium">
                        {r.cost !== '-' ? formatCurrency(r.cost) : '-'}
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

    // 2. BOMs
    if (section === 'boms') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Bill of Materials (BOM)</h1>
              <p className="text-muted-foreground mt-1">Standard recipes and ingredient proportions</p>
            </div>
            <Button>
              <Plus className="mr-2 h-4 w-4" /> Add BOM
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Active Recipes</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>BOM Code</TableHead>
                    <TableHead>Finished Good</TableHead>
                    <TableHead>Batch Size</TableHead>
                    <TableHead>Key Ingredients</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { code: 'BOM-MRK-200', product: 'Murukku 200g', batch: '200 pkts (40 kg)', ingredients: 'Flour (30kg), Oil (6L), Spices (4kg)', status: 'ACTIVE' },
                    { code: 'BOM-MIX-150', product: 'Mixture 150g', batch: '300 pkts (45 kg)', ingredients: 'Besan (25kg), Peanuts (10kg), Oil (8L)', status: 'ACTIVE' },
                    { code: 'BOM-CHP-100', product: 'Chips 100g', batch: '500 pkts (50 kg)', ingredients: 'Potatoes (40kg), Oil (8L), Salt (2kg)', status: 'ACTIVE' },
                  ].map((bom) => (
                    <TableRow key={bom.code}>
                      <TableCell className="font-medium">{bom.code}</TableCell>
                      <TableCell>{bom.product}</TableCell>
                      <TableCell>{bom.batch}</TableCell>
                      <TableCell className="text-muted-foreground">{bom.ingredients}</TableCell>
                      <TableCell>
                        <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium bg-green-100 text-green-800">
                          {bom.status}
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

    // 3. Material Issues
    if (section === 'issues') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Material Issues</h1>
              <p className="text-muted-foreground mt-1">Raw material dispatches from warehouse to floor</p>
            </div>
            <Button>
              <Plus className="mr-2 h-4 w-4" /> Issue Materials
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Recent Issue Slips</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Issue #</TableHead>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Item</TableHead>
                    <TableHead className="text-right">Quantity</TableHead>
                    <TableHead>Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { no: 'ISS-000001', batch: 'PRN-000001', item: 'Flour (Rice/Urad)', qty: '30 kg', date: '2024-01-15' },
                    { no: 'ISS-000002', batch: 'PRN-000001', item: 'Cooking Oil', qty: '6 L', date: '2024-01-15' },
                    { no: 'ISS-000003', batch: 'PRN-000002', item: 'Besan & Peanuts', qty: '35 kg', date: '2024-01-16' },
                  ].map((i) => (
                    <TableRow key={i.no}>
                      <TableCell className="font-medium">{i.no}</TableCell>
                      <TableCell>{i.batch}</TableCell>
                      <TableCell>{i.item}</TableCell>
                      <TableCell className="text-right">{i.qty}</TableCell>
                      <TableCell>{formatDate(i.date)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 4. Output Recording
    if (section === 'output') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Output Recording</h1>
              <p className="text-muted-foreground mt-1">Record finished goods packaged and accepted</p>
            </div>
            <Button>
              <Plus className="mr-2 h-4 w-4" /> Record Output
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Output Logs</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead className="text-right">Planned (pkts)</TableHead>
                    <TableHead className="text-right">Produced (pkts)</TableHead>
                    <TableHead className="text-right">Rejected (pkts)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { batch: 'PRN-000001', product: 'Murukku 200g', planned: 200, good: 188, rej: 4 },
                    { batch: 'PRN-000002', product: 'Mixture 150g', planned: 300, good: 295, rej: 2 },
                  ].map((o) => (
                    <TableRow key={o.batch}>
                      <TableCell className="font-medium">{o.batch}</TableCell>
                      <TableCell>{o.product}</TableCell>
                      <TableCell className="text-right">{o.planned}</TableCell>
                      <TableCell className="text-right font-medium text-green-600">{o.good}</TableCell>
                      <TableCell className="text-right text-red-600">{o.rej}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 5. Variance Analysis
    if (section === 'variance') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Yield Variance Analysis</h1>
            <p className="text-muted-foreground mt-1">Audit standard vs actual yield and 3% tolerance alerts</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Variance Register</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead className="text-right">Expected</TableHead>
                    <TableHead className="text-right">Actual</TableHead>
                    <TableHead className="text-right">Variance %</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { batch: 'PRN-000001', product: 'Murukku 200g', exp: 200, act: 188, var: '-6.0%', alert: true },
                    { batch: 'PRN-000002', product: 'Mixture 150g', exp: 300, act: 295, var: '-1.7%', alert: false },
                    { batch: 'PRN-000003', product: 'Chips 100g', exp: 500, act: 485, var: '-3.0%', alert: false },
                  ].map((v) => (
                    <TableRow key={v.batch}>
                      <TableCell className="font-medium">{v.batch}</TableCell>
                      <TableCell>{v.product}</TableCell>
                      <TableCell className="text-right">{v.exp}</TableCell>
                      <TableCell className="text-right">{v.act}</TableCell>
                      <TableCell className={`text-right font-bold ${v.alert ? 'text-red-600' : 'text-green-600'}`}>
                        {v.var}
                      </TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          v.alert ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'
                        }`}>
                          {v.alert ? 'EXCEEDED TOLERANCE' : 'WITHIN TOLERANCE'}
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

    // 6. Wastage
    if (section === 'waste') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Wastage &amp; Scrap Logs</h1>
            <p className="text-muted-foreground mt-1">Track burnt, broken, and oil degradation losses</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Wastage Incidents</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Reason</TableHead>
                    <TableHead className="text-right">Scrap Weight</TableHead>
                    <TableHead className="text-right">Estimated Loss</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { batch: 'PRN-000001', reason: 'Dough Breakage during extrusion', scrap: '1.2 kg', loss: '₹145.00' },
                    { batch: 'PRN-000002', reason: 'Frying temperature variation', scrap: '0.8 kg', loss: '₹95.00' },
                  ].map((w, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{w.batch}</TableCell>
                      <TableCell>{w.reason}</TableCell>
                      <TableCell className="text-right">{w.scrap}</TableCell>
                      <TableCell className="text-right font-medium text-red-600">{w.loss}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 7. Costing
    if (section === 'costing') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Batch Costing Audit</h1>
            <p className="text-muted-foreground mt-1">Calculate material, overhead, and unit packet cost</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Unit Production Cost Breakdown</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead className="text-right">Material Cost</TableHead>
                    <TableHead className="text-right">Overhead Cost</TableHead>
                    <TableHead className="text-right">Waste Cost</TableHead>
                    <TableHead className="text-right">Final Cost/Pkt</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { batch: 'PRN-000001', product: 'Murukku 200g', mat: '₹4,850.00', owh: '₹850.00', wst: '₹154.00', unit: '₹31.14' },
                    { batch: 'PRN-000002', product: 'Mixture 150g', mat: '₹6,900.00', owh: '₹1,200.00', wst: '₹95.00', unit: '₹28.50' },
                  ].map((c) => (
                    <TableRow key={c.batch}>
                      <TableCell className="font-medium">{c.batch}</TableCell>
                      <TableCell>{c.product}</TableCell>
                      <TableCell className="text-right">{c.mat}</TableCell>
                      <TableCell className="text-right">{c.owh}</TableCell>
                      <TableCell className="text-right">{c.wst}</TableCell>
                      <TableCell className="text-right font-bold text-green-700">{c.unit}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 8. Reports
    if (section === 'reports') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Production Reports</h1>
            <p className="text-muted-foreground mt-1">Shift logs, efficiency benchmarks, and downtime records</p>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Shift Productivity Report</CardTitle>
                <CardDescription>Daily output metrics per worker shift</CardDescription>
              </CardHeader>
              <CardContent>
                <Button variant="outline" asChild>
                  <Link href="/reports/generate?type=PRODUCTION_SHIFT">Export Shift Log</Link>
                </Button>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Material Consumption Audit</CardTitle>
                <CardDescription>Raw material usage versus standard BOM</CardDescription>
              </CardHeader>
              <CardContent>
                <Button variant="outline" asChild>
                  <Link href="/reports/generate?type=MATERIAL_CONSUMPTION">Export Consumption Log</Link>
                </Button>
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
          <p className="text-muted-foreground mt-1">Production view: /dashboard/production/{slug.join('/')}</p>
        </div>
      </div>
    )
  }

  return <>{renderContent()}</>
}
