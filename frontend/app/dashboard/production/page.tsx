import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { ProductionSidebar } from '@/components/layout/production-sidebar'
import { ProductionDashboardContent } from '@/components/dashboard/production-dashboard-content'

export default async function ProductionDashboardPage() {
  await requireRole(['OWNER', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR'])
  return (
    <DashboardLayout sidebar={<ProductionSidebar />}>
      <ProductionDashboardContent />
    </DashboardLayout>
  )
}
