import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { SalesmanSidebar } from '@/components/layout/salesman-sidebar'
import { SalesmanDashboardContent } from '@/components/dashboard/salesman-dashboard-content'

export default async function SalesmanDashboardPage() {
  await requireRole(['SALESMAN'])
  return (
    <DashboardLayout sidebar={<SalesmanSidebar />}>
      <SalesmanDashboardContent />
    </DashboardLayout>
  )
}
