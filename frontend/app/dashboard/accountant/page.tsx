import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { AccountantSidebar } from '@/components/layout/accountant-sidebar'
import { AccountantDashboardContent } from '@/components/dashboard/accountant-dashboard-content'

export default async function AccountantDashboardPage() {
  await requireRole(['OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT'])
  return (
    <DashboardLayout sidebar={<AccountantSidebar />}>
      <AccountantDashboardContent />
    </DashboardLayout>
  )
}
