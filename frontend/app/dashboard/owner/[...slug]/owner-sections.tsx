import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  TrendingUp,
  DollarSign,
  Package,
  Warehouse,
  Factory,
  Users,
  Truck,
  Settings,
  Download,
  Calendar,
} from 'lucide-react'
import Link from 'next/link'

export default function OwnerSections({ slug }: { slug: string[] }) {
  const section = slug[0] || 'overview'

  const renderContent = () => {
    if (section === 'sales') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Sales Orders Executive Overview</h1>
            <p className="text-muted-foreground mt-1">Consolidated revenue, bookings, and fulfillment trends</p>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">MTD Sales Revenue</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">₹2,45,750</div>
                <p className="text-xs text-muted-foreground">+12.5% vs previous month</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Total Orders Booked</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">148</div>
                <p className="text-xs text-muted-foreground">98% fulfillment rate</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Average Order Value</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">₹8,450</div>
                <p className="text-xs text-muted-foreground">Across all customer categories</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Top Sales Channels</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Customer / Channel</TableHead>
                    <TableHead>Orders Count</TableHead>
                    <TableHead className="text-right">Volume (Packets)</TableHead>
                    <TableHead className="text-right">Total Revenue</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { channel: 'Supermarket Chains', orders: 42, packets: 3400, revenue: '1,02,000.00' },
                    { channel: 'Wholesale Distributors', orders: 38, packets: 2900, revenue: '87,000.00' },
                    { channel: 'Direct Retailers', orders: 68, packets: 1890, revenue: '56,750.00' },
                  ].map((row, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{row.channel}</TableCell>
                      <TableCell>{row.orders}</TableCell>
                      <TableCell className="text-right">{row.packets}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(row.revenue)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    if (section === 'production') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Factory Production Operations</h1>
            <p className="text-muted-foreground mt-1">Batch yield, efficiency, and batch costing audit</p>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Active Batch Runs</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">4</div>
                <p className="text-xs text-muted-foreground">Currently on production lines</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Average Batch Yield</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">96.8%</div>
                <p className="text-xs text-muted-foreground">Target standard: 97.0%</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Average Cost per Packet</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">₹30.45</div>
                <p className="text-xs text-muted-foreground">Material + Labor + Overhead</p>
              </CardContent>
            </Card>
          </div>
        </div>
      )
    }

    if (section === 'inventory') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Inventory &amp; Stock Valuation</h1>
            <p className="text-muted-foreground mt-1">Raw material, packaging, and finished goods stock ledger</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Warehouse Stock Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Category</TableHead>
                    <TableHead>Total Items</TableHead>
                    <TableHead>Low Stock Flags</TableHead>
                    <TableHead className="text-right">Valuation (Cost)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { cat: 'Finished Goods', items: 12, flags: 0, val: '61,700.00' },
                    { cat: 'Raw Materials (Flour, Oil, Spices)', items: 8, flags: 2, val: '45,600.00' },
                    { cat: 'Packaging Pouches & Boxes', items: 6, flags: 1, val: '18,300.00' },
                  ].map((row, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{row.cat}</TableCell>
                      <TableCell>{row.items}</TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          row.flags > 0 ? 'bg-orange-100 text-orange-800' : 'bg-green-100 text-green-800'
                        }`}>
                          {row.flags} items
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(row.val)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    if (section === 'reports') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Executive Management Reports</h1>
            <p className="text-muted-foreground mt-1">Profitability, cost variance, and tax reports</p>
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[
              { title: 'Monthly Profit & Loss', desc: 'Gross margin by product line and channel', href: '/reports/generate?type=SALES_REGISTER' },
              { title: 'GST Compliance Register', desc: 'Outward supplies, ITC, and net liability', href: '/reports/generate?type=GST_OUTWARD' },
              { title: 'Production Variance Audit', desc: 'Standard vs actual raw material usage', href: '/dashboard/production/variance' },
            ].map((rep, idx) => (
              <Card key={idx}>
                <CardHeader>
                  <CardTitle className="text-lg">{rep.title}</CardTitle>
                  <CardDescription>{rep.desc}</CardDescription>
                </CardHeader>
                <CardContent>
                  <Button variant="outline" className="w-full" asChild>
                    <Link href={rep.href}>
                      <Download className="mr-2 h-4 w-4" /> View Report
                    </Link>
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )
    }

    if (section === 'customers') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Customer Accounts &amp; Exposure</h1>
            <p className="text-muted-foreground mt-1">Receivables aging, credit limits, and purchase volumes</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Top Accounts</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Customer</TableHead>
                    <TableHead>City</TableHead>
                    <TableHead className="text-right">Credit Limit</TableHead>
                    <TableHead className="text-right">Outstanding Balance</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { name: 'Supermarket D', city: 'Madurai', limit: '150000.00', out: '18625.00' },
                    { name: 'Distributor B', city: 'Bengaluru', limit: '100000.00', out: '6300.00' },
                    { name: 'Wholesale C', city: 'Coimbatore', limit: '75000.00', out: '5750.00' },
                    { name: 'Retailer A', city: 'Chennai', limit: '50000.00', out: '3875.00' },
                  ].map((c, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{c.name}</TableCell>
                      <TableCell>{c.city}</TableCell>
                      <TableCell className="text-right">{formatCurrency(c.limit)}</TableCell>
                      <TableCell className="text-right font-medium text-orange-600">{formatCurrency(c.out)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    if (section === 'suppliers') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Supplier Directory</h1>
            <p className="text-muted-foreground mt-1">Raw material vendors and procurement terms</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Active Suppliers</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Supplier Name</TableHead>
                    <TableHead>Material Supplied</TableHead>
                    <TableHead>GSTIN</TableHead>
                    <TableHead>Payment Terms</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { name: 'Kaveri Flour Mills', item: 'Rice & Urad Flour', gstin: '33AAACK1111A1Z1', terms: 'Net 30 Days' },
                    { name: 'Sunrise Agro Oils', item: 'Refined Cooking Oil', gstin: '33BBBCS2222B2Z2', terms: 'Net 15 Days' },
                    { name: 'Spice Route Traders', item: 'Chilli, Asafoetida, Salt', gstin: '33CCCST3333C3Z3', terms: 'Immediate (Spot)' },
                  ].map((s, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{s.name}</TableCell>
                      <TableCell>{s.item}</TableCell>
                      <TableCell className="font-mono text-xs">{s.gstin}</TableCell>
                      <TableCell>{s.terms}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    if (section === 'settings') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Owner Configurations</h1>
            <p className="text-muted-foreground mt-1">Factory operational thresholds and business rules</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Business Controls</CardTitle>
              <CardDescription>Configure tolerances and approval rules</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium">Production Yield Tolerance</h4>
                  <p className="text-sm text-muted-foreground mt-1">Current: 3.0% threshold before supervisor alert</p>
                </div>
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium">Mandatory Order Approval</h4>
                  <p className="text-sm text-muted-foreground mt-1">Orders exceeding ₹10,000 require admin sign-off</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )
    }

    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight capitalize">{section.replace(/-/g, ' ')}</h1>
          <p className="text-muted-foreground mt-1">Owner view for /dashboard/owner/{slug.join('/')}</p>
        </div>
      </div>
    )
  }

  return <>{renderContent()}</>
}
