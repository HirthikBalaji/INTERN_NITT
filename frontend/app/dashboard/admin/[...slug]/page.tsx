import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { AdminSidebar } from '@/components/layout/admin-sidebar'
import AdminSections from './admin-sections'

export default async function AdminSublinkPage({ params }: { params: { slug: string[] } }) {
  await requireRole(['OWNER', 'FACTORY_ADMIN'])
  const slug = params?.slug || []
  return (
    <DashboardLayout sidebar={<AdminSidebar />}>
      <AdminSections slug={slug} />
    </DashboardLayout>
  )
}
