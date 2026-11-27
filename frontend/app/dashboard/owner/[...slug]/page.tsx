import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { OwnerSidebar } from '@/components/layout/owner-sidebar'
import OwnerSections from './owner-sections'

export default async function OwnerSublinkPage({ params }: { params: { slug: string[] } }) {
  await requireRole(['OWNER'])
  const slug = params?.slug || []
  return (
    <DashboardLayout sidebar={<OwnerSidebar />}>
      <OwnerSections slug={slug} />
    </DashboardLayout>
  )
}
