import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { AdminSidebar } from '@/components/layout/admin-sidebar'
import { AdminDashboardContent } from '@/components/dashboard/admin-dashboard-content'

export default async function AdminDashboardPage() {
  await requireRole(['OWNER', 'FACTORY_ADMIN'])
  return (
    <DashboardLayout sidebar={<AdminSidebar />}>
      <AdminDashboardContent />
    </DashboardLayout>
  )
}
