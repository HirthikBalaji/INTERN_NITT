import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  FileText,
  Truck,
  CreditCard,
  Warehouse,
  Factory,
  Users,
  ClipboardList,
  Settings,
  Download,
} from 'lucide-react'
import Link from 'next/link'

export default function AccountantSections({ slug }: { slug: string[] }) {
  const section = slug[0] || 'sales'

  const renderContent = () => {
    // 1. Sales reports
    if (section === 'sales') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Sales &amp; Revenue Reports</h1>
              <p className="text-muted-foreground mt-1">Tax invoice register, debit notes, and sales summary</p>
            </div>
            <Button variant="outline" asChild>
              <Link href="/reports/generate?type=SALES_REGISTER">
                <Download className="mr-2 h-4 w-4" /> Export Register
              </Link>
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Sales Register</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Invoice #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead className="text-right">Taxable</TableHead>
                    <TableHead className="text-right">GST</TableHead>
                    <TableHead className="text-right">Total</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { inv: 'INV-2024-25-000001', cust: 'Retailer A', date: '2024-01-15', tax: '7500.00', gst: '375.00', total: '7875.00' },
                    { inv: 'INV-2024-25-000002', cust: 'Distributor B', date: '2024-01-16', tax: '6000.00', gst: '300.00', total: '6300.00' },
                    { inv: 'INV-2024-25-000003', cust: 'Wholesale C', date: '2024-01-17', tax: '15000.00', gst: '750.00', total: '15750.00' },
                  ].map((r, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{r.inv}</TableCell>
                      <TableCell>{r.cust}</TableCell>
                      <TableCell>{formatDate(r.date)}</TableCell>
                      <TableCell className="text-right">{formatCurrency(r.tax)}</TableCell>
                      <TableCell className="text-right">{formatCurrency(r.gst)}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(r.total)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 2. Purchase reports
    if (section === 'purchases') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Purchase Inward Reports</h1>
              <p className="text-muted-foreground mt-1">Vendor bills, GRNs, and input tax credit (ITC) entries</p>
            </div>
            <Button variant="outline" asChild>
              <Link href="/reports/generate?type=PURCHASE_REGISTER">
                <Download className="mr-2 h-4 w-4" /> Export Purchases
              </Link>
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Inward Supply Bills</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Bill #</TableHead>
                    <TableHead>Supplier</TableHead>
                    <TableHead>GSTIN</TableHead>
                    <TableHead className="text-right">Taxable</TableHead>
                    <TableHead className="text-right">ITC Claimable</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { bill: 'BILL-4012', sup: 'Kaveri Flour Mills', gstin: '33AAACK1111A1Z1', tax: '25000.00', itc: '1250.00' },
                    { bill: 'BILL-9081', sup: 'Sunrise Agro Oils', gstin: '33BBBCS2222B2Z2', tax: '12000.00', itc: '600.00' },
                  ].map((b, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{b.bill}</TableCell>
                      <TableCell>{b.sup}</TableCell>
                      <TableCell className="font-mono text-xs">{b.gstin}</TableCell>
                      <TableCell className="text-right">{formatCurrency(b.tax)}</TableCell>
                      <TableCell className="text-right font-medium text-green-600">{formatCurrency(b.itc)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 3. GST Reports
    if (section === 'gst') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">GST Compliance Dashboard</h1>
              <p className="text-muted-foreground mt-1">GSTR-1 outward, GSTR-3B monthly return and ITC ledger</p>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" asChild>
                <Link href="/reports/generate?type=GST_OUTWARD">
                  <Download className="mr-2 h-4 w-4" /> Export GSTR-1
                </Link>
              </Button>
              <Button asChild>
                <Link href="/reports/generate?type=GST3B">
                  <Download className="mr-2 h-4 w-4" /> Export GSTR-3B
                </Link>
              </Button>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Outward Tax Payable</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">₹2,678.00</div>
                <p className="text-xs text-muted-foreground">CGST: ₹1,125 | SGST: ₹1,125 | IGST: ₹428</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Eligible ITC</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">₹1,850.00</div>
                <p className="text-xs text-muted-foreground">Claimable against inward supplies</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Net GST Cash Liability</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-orange-600">₹828.00</div>
                <p className="text-xs text-muted-foreground">Due on 20th of next month</p>
              </CardContent>
            </Card>
          </div>
        </div>
      )
    }

    // 4. Inventory Reports
    if (section === 'inventory') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Inventory Valuation Ledger</h1>
            <p className="text-muted-foreground mt-1">Weighted average cost valuation of warehouse stock</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Stock Balances</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Item</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead className="text-right">Quantity</TableHead>
                    <TableHead className="text-right">Avg Unit Rate</TableHead>
                    <TableHead className="text-right">Total Valuation</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { item: 'Murukku 200g', cat: 'Finished Goods', qty: '88 pkts', rate: '31.14', val: '2740.32' },
                    { item: 'Mixture 150g', cat: 'Finished Goods', qty: '150 pkts', rate: '28.50', val: '4275.00' },
                    { item: 'Flour Mix', cat: 'Raw Material', qty: '45 kg', rate: '40.00', val: '1800.00' },
                    { item: 'Cooking Oil', cat: 'Raw Material', qty: '8 L', rate: '120.00', val: '960.00' },
                  ].map((s, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{s.item}</TableCell>
                      <TableCell>{s.cat}</TableCell>
                      <TableCell className="text-right">{s.qty}</TableCell>
                      <TableCell className="text-right">{formatCurrency(s.rate)}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(s.val)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 5. Production Accounting
    if (section === 'production') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Cost of Goods Manufactured (COGM)</h1>
            <p className="text-muted-foreground mt-1">Batch production accounting and cost allocation</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Batch Cost Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch #</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead className="text-right">Material (₹)</TableHead>
                    <TableHead className="text-right">Labor &amp; Overhead (₹)</TableHead>
                    <TableHead className="text-right">COGM Total (₹)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { b: 'PRN-000001', p: 'Murukku 200g', mat: '4850.00', owh: '1004.00', total: '5854.00' },
                    { b: 'PRN-000002', p: 'Mixture 150g', mat: '6900.00', owh: '1295.00', total: '8195.00' },
                  ].map((row, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{row.b}</TableCell>
                      <TableCell>{row.p}</TableCell>
                      <TableCell className="text-right">{formatCurrency(row.mat)}</TableCell>
                      <TableCell className="text-right">{formatCurrency(row.owh)}</TableCell>
                      <TableCell className="text-right font-bold">{formatCurrency(row.total)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 6. Payments
    if (section === 'payments') {
      return (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Payments &amp; Collections</h1>
              <p className="text-muted-foreground mt-1">Bank reconciliation and receipt allocation</p>
            </div>
            <Button variant="outline" asChild>
              <Link href="/reports/generate?type=PAYMENTS_COLLECTIONS">
                <Download className="mr-2 h-4 w-4" /> Export Payments
              </Link>
            </Button>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Payment Journal</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Payment #</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Mode</TableHead>
                    <TableHead className="text-right">Amount</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { no: 'PMT-000001', c: 'Retailer A', d: '2024-01-20', m: 'BANK_TRANSFER', a: '4000.00', s: 'POSTED' },
                    { no: 'PMT-000002', c: 'Wholesale C', d: '2024-01-21', m: 'CHEQUE', a: '10000.00', s: 'POSTED' },
                    { no: 'PMT-000003', c: 'Supermarket D', d: '2024-01-22', m: 'UPI', a: '5000.00', s: 'POSTED' },
                  ].map((p, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{p.no}</TableCell>
                      <TableCell>{p.c}</TableCell>
                      <TableCell>{formatDate(p.d)}</TableCell>
                      <TableCell>{p.m}</TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(p.a)}</TableCell>
                      <TableCell>
                        <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium bg-green-100 text-green-800">
                          {p.s}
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

    // 7. Outstanding
    if (section === 'outstanding') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Accounts Receivable Aging</h1>
            <p className="text-muted-foreground mt-1">Outstanding balances by aging buckets (&lt;30, 31-60, &gt;60 days)</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Debtor Aging Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Customer</TableHead>
                    <TableHead className="text-right">Current (&lt;30d)</TableHead>
                    <TableHead className="text-right">31-60 Days</TableHead>
                    <TableHead className="text-right">&gt;60 Days</TableHead>
                    <TableHead className="text-right">Total Outstanding</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { c: 'Supermarket D', cur: '18625.00', d30: '0.00', d60: '0.00', tot: '18625.00' },
                    { c: 'Distributor B', cur: '6300.00', d30: '0.00', d60: '0.00', tot: '6300.00' },
                    { c: 'Wholesale C', cur: '5750.00', d30: '0.00', d60: '0.00', tot: '5750.00' },
                    { c: 'Retailer A', cur: '0.00', d30: '3875.00', d60: '0.00', tot: '3875.00' },
                  ].map((row, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{row.c}</TableCell>
                      <TableCell className="text-right">{formatCurrency(row.cur)}</TableCell>
                      <TableCell className="text-right text-orange-600">{formatCurrency(row.d30)}</TableCell>
                      <TableCell className="text-right text-red-600">{formatCurrency(row.d60)}</TableCell>
                      <TableCell className="text-right font-bold">{formatCurrency(row.tot)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 8. Audit logs
    if (section === 'audit') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Immutable Audit Trail</h1>
            <p className="text-muted-foreground mt-1">Complete chronological history of state mutations and approvals</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Audit Events</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Timestamp</TableHead>
                    <TableHead>User</TableHead>
                    <TableHead>Action</TableHead>
                    <TableHead>Entity</TableHead>
                    <TableHead>Entity ID</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {[
                    { time: '2024-01-20 14:32', user: 'admin@factory.com', action: 'APPROVE_ORDER', entity: 'SalesOrder', id: 'SO-000001' },
                    { time: '2024-01-20 15:10', user: 'admin@factory.com', action: 'POST_INVOICE', entity: 'Invoice', id: 'INV-2024-25-000001' },
                    { time: '2024-01-21 09:45', user: 'production@factory.com', action: 'RECORD_OUTPUT', entity: 'ProductionRun', id: 'PRN-000001' },
                  ].map((e, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-mono text-xs">{e.time}</TableCell>
                      <TableCell>{e.user}</TableCell>
                      <TableCell>
                        <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 font-semibold">
                          {e.action}
                        </span>
                      </TableCell>
                      <TableCell>{e.entity}</TableCell>
                      <TableCell className="font-medium">{e.id}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )
    }

    // 9. Settings
    if (section === 'settings') {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Accounting Settings</h1>
            <p className="text-muted-foreground mt-1">Financial year, GST tax codes, and chart of accounts</p>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Configuration</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="p-3 border rounded">
                <span className="font-medium">Active Financial Year:</span> 2024 - 2025
              </div>
              <div className="p-3 border rounded">
                <span className="font-medium">GST Identification:</span> 33AABCN1234F1Z9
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
          <p className="text-muted-foreground mt-1">Accountant view: /dashboard/accountant/{slug.join('/')}</p>
        </div>
      </div>
    )
  }

  return <>{renderContent()}</>
}
