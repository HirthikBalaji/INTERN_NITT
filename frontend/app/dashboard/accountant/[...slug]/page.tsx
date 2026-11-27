import { requireRole } from '@/lib/auth-guard'
import { DashboardLayout } from '@/components/layout/dashboard-layout'
import { AccountantSidebar } from '@/components/layout/accountant-sidebar'
import AccountantSections from './accountant-sections'

export default async function AccountantSublinkPage({ params }: { params: { slug: string[] } }) {
  await requireRole(['OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT'])
  const slug = params?.slug || []
  return (
    <DashboardLayout sidebar={<AccountantSidebar />}>
      <AccountantSections slug={slug} />
    </DashboardLayout>
  )
}
