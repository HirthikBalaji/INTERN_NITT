import { requireRole } from '@/lib/auth-guard'
import ReportGenerateContent from './report-generate-content'

/**
 * Reports are read-only and limited to owner/admin/accountant, matching the
 * documented role matrix.
 */
export default async function ReportGeneratePage() {
  await requireRole(['OWNER', 'FACTORY_ADMIN', 'ACCOUNTANT'])
  return <ReportGenerateContent />
}
