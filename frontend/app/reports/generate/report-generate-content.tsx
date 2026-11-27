'use client'

import { useSearchParams } from 'next/navigation'
import { Suspense } from 'react'
import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Download, ArrowLeft, FileText, CheckCircle2, Calendar, Loader2 } from 'lucide-react'
import { useState } from 'react'

type Paginated<T> = { results: T[]; count: number }

function ReportGenerateInner() {
  const searchParams = useSearchParams()
  const reportType = searchParams.get('type') || 'GENERAL'
  const [downloaded, setDownloaded] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState('')

  const typesQuery = useQuery({
    queryKey: ['reports', 'types'],
    queryFn: () => api.getReportTypes() as Promise<any>,
  })

  const dataQuery = useQuery({
    queryKey: ['reports', reportType],
    queryFn: () => api.generateReport({ report_type: reportType, export_format: 'JSON' }) as Promise<any>,
    enabled: Boolean(reportType),
  })

  const reportTypes: string[] = Array.isArray(typesQuery.data)
    ? typesQuery.data
    : typesQuery.data?.report_types ?? []

  const reportTitle =
    reportTypes.find((t) => t === reportType)?.replace(/_/g, ' ').toLowerCase() ??
    reportType.replace(/_/g, ' ').toLowerCase()

  const rows: Record<string, any>[] = Array.isArray(dataQuery.data?.data)
    ? dataQuery.data.data
    : Array.isArray(dataQuery.data?.results)
      ? dataQuery.data.results
      : []

  const headers: string[] = rows.length > 0 ? Object.keys(rows[0]) : []

  const handleDownload = async (format: 'CSV' | 'EXCEL') => {
    setDownloading(true)
    setError('')
    try {
      const response = await api.generateReport({
        report_type: reportType,
        export_format: format,
      })

      const blob =
        response.data instanceof Blob
          ? response.data
          : new Blob([JSON.stringify(response.data, null, 2)], {
              type: 'application/json',
            })

      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.setAttribute(
        'download',
        `${reportType.toLowerCase()}_report.${format === 'CSV' ? 'csv' : 'xlsx'}`
      )
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
      setDownloaded(true)
    } catch {
      setError('Report generation failed. Please try again.')
    } finally {
      setDownloading(false)
    }
  }

  const loading = typesQuery.isLoading || dataQuery.isLoading

  return (
    <div className="min-h-screen bg-background p-6 lg:p-10 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Dashboard
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight capitalize">{reportTitle} Report</h1>
            <p className="text-muted-foreground text-sm">
              Live data from the ERP database, scoped to your role.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => handleDownload('CSV')} disabled={downloading}>
            <Download className="mr-2 h-4 w-4" />
            Download CSV
          </Button>
          <Button onClick={() => handleDownload('EXCEL')} disabled={downloading}>
            {downloading ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <FileText className="mr-2 h-4 w-4" />
            )}
            Download Excel
          </Button>
        </div>
      </div>

      {downloaded && (
        <div className="p-4 bg-green-50 border border-green-200 rounded-lg flex items-center gap-3 text-green-800">
          <CheckCircle2 className="h-5 w-5 text-green-600" />
          <span>Report exported successfully. Your download has started.</span>
        </div>
      )}

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-800" role="alert">
          {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Report Preview</CardTitle>
              <CardDescription>Generated from live ERP records</CardDescription>
            </div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Calendar className="h-4 w-4" />
              <span>Rows: {rows.length}</span>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              Loading report data…
            </div>
          ) : rows.length === 0 ? (
            <div className="py-12 text-center text-muted-foreground">
              No records available for this report type.
            </div>
          ) : (
            <div className="rounded-md border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    {headers.map((header) => (
                      <TableHead key={header}>{header.replace(/_/g, ' ')}</TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rows.map((row, rowIdx) => (
                    <TableRow key={rowIdx}>
                      {headers.map((header) => (
                        <TableCell key={header}>
                          {row[header] === null || row[header] === undefined
                            ? '—'
                            : String(row[header])}
                        </TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default function ReportGenerateContent() {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center bg-background text-muted-foreground">Loading report…</div>}>
      <ReportGenerateInner />
    </Suspense>
  )
}
