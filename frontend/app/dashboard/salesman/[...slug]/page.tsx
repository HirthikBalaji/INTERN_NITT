import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { SalesmanSidebar } from '@/components/layout/salesman-sidebar'
import SalesmanSections from './salesman-sections'

export default async function SalesmanSublinkPage({ params }: { params: { slug: string[] } }) {
  await requireRole(['SALESMAN'])
  const slug = params?.slug || []
  return (
    <DashboardLayout sidebar={<SalesmanSidebar />}>
      <SalesmanSections slug={slug} />
    </DashboardLayout>
  )
}
