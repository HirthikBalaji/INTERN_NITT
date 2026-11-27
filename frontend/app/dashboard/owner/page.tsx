import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { OwnerSidebar } from '@/components/layout/owner-sidebar'
import { OwnerDashboardContent } from '@/components/dashboard/owner-dashboard-content'

export default async function OwnerDashboardPage() {
  await requireRole(['OWNER'])
  return (
    <DashboardLayout sidebar={<OwnerSidebar />}>
      <OwnerDashboardContent />
    </DashboardLayout>
  )
}
