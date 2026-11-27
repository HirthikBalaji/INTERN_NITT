import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { ProductionSidebar } from '@/components/layout/production-sidebar'
import ProductionSections from './production-sections'

export default async function ProductionSublinkPage({ params }: { params: { slug: string[] } }) {
  await requireRole(['OWNER', 'FACTORY_ADMIN', 'PRODUCTION_SUPERVISOR'])
  const slug = params?.slug || []
  return (
    <DashboardLayout sidebar={<ProductionSidebar />}>
      <ProductionSections slug={slug} />
    </DashboardLayout>
  )
}
